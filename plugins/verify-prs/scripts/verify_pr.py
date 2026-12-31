"""Run Claude Code's own /verify on a pull request and comment the result.

  verify_pr.py hook                    PostToolUse hook: reads the event on stdin
  verify_pr.py run <pull request URL>  one run; --dry-run prints and posts nothing

The hook does the run itself, so closing the session stops it, and a stopped run
cleans up and posts nothing. It exits 2, which wakes the session, only when a
verdict is FAIL. Every other outcome, its own errors included, exits 0 or 1.
"""

import contextlib
import datetime
import fcntl
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import traceback

RUNNING = "VERIFY_PRS_RUNNING"  # set for the run, so its own commands start no other
RUN_LIMIT = 45 * 60  # seconds for one /verify
NEW = 30 * 60  # a pull request older than this wasn't opened by the command
COMMENT_LIMIT = 60_000  # GitHub refuses a comment over 65,536 characters
CREATES = re.compile(r"\bgh\b[^\n;|&]*?\bpr\s+(?:create|new)\b")
URL = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
VERDICT = re.compile(r"^\W*Verdict:?\W*(PASS|FAIL|BLOCKED|SKIP)\b", re.M)

PROMPT = """/verify the pull request checked out here, {url}. The change is `git diff origin/HEAD...`, and its title and description are in `.git/pull-request.md`.

You are running unattended in a throwaway clone, on a computer where other work is going on:
- Whatever already listens on a port belongs to someone else: never connect to it, change it or stop it. Before you start anything, check each port it uses with `lsof -nP -iTCP:<port> -sTCP:LISTEN`. If one is taken, use another; if that can't be done, the verdict is BLOCKED.
- Use only local services and made-up data, never production's addresses or credentials.
- Docker Compose has a project name of its own here, in COMPOSE_PROJECT_NAME. Keep it.
- There is no browser extension. Drive pages headless with the repo's own Playwright.
- Don't change the code, commit or push. Stop every server you started.
- Your final message is posted on the pull request and is all the reader sees, so say in words what a screenshot shows."""


def data_dir():
    path = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.expanduser("~/.claude/plugins/data/verify-prs")
    os.makedirs(path, exist_ok=True)
    return path


def listed(repo):
    names = re.split(r"[,\s]+", os.environ.get("CLAUDE_PLUGIN_OPTION_REPOS", ""))
    return repo.lower() in {name.lower() for name in names if name}


def output(*command, **options):
    return subprocess.run(command, check=True, capture_output=True, text=True, **options).stdout


def created(event):
    """The pull requests a command opened: (repo, number) pairs from its output."""
    if not CREATES.search(event.get("tool_input", {}).get("command", "")):
        return []
    response = event.get("tool_response")
    text = response.get("stdout", "") if isinstance(response, dict) else str(response or "")
    return list(dict.fromkeys(URL.findall(text)))


def hook():
    if os.environ.get(RUNNING):
        return 0
    urls = [f"https://github.com/{repo}/pull/{number}"
            for repo, number in created(json.load(sys.stdin)) if listed(repo)]
    failed = []
    for url in urls:
        with open(os.path.join(data_dir(), "log.txt"), "a", encoding="utf-8") as log, contextlib.redirect_stdout(log):
            verdict, report, head = run(url, new_only=True) or (None, None, None)
        if verdict == "FAIL":
            failed.append(f"/verify says FAIL for {url} at {head[:7]}. "
                          f"The report, also posted there as a comment:\n\n{report[:8000]}")
    if not failed:
        return 0
    print("\n\n".join(failed) + "\n\nTell the user. If the change caused the failure, fix it and push to the "
          "same branch. /verify doesn't run again by itself on a push.", file=sys.stderr)
    return 2


def clone(pull, repo, folder):
    """The pull request's head on a local branch, with origin/HEAD on its base."""
    output("gh", "repo", "clone", repo, folder, "--", "--quiet")

    def git(*arguments):
        return output("git", "-C", folder, *arguments)

    git("fetch", "--quiet", "origin", f"pull/{pull['number']}/head")
    git("checkout", "--quiet", "--no-track", "-B", "pull-request", pull["headRefOid"])
    git("remote", "set-head", "origin", pull["baseRefName"])
    git("remote", "set-url", "--push", "origin", "no-pushing-from-a-verify-run")
    # A skill the repo saved under this name would replace Claude Code's own.
    own = git("ls-files", "-z", ".claude/skills/verify").split("\0")[:-1]
    if own:
        git("update-index", "--skip-worktree", *own)
        shutil.rmtree(os.path.join(folder, ".claude/skills/verify"), ignore_errors=True)
    with open(os.path.join(folder, ".git/pull-request.md"), "w", encoding="utf-8") as f:
        f.write(f"# {pull['title']}\n\n{pull['body']}\n")


def verify(url, folder, scratch, project):
    """Run /verify in the clone. Returns (verdict, report)."""
    claude = shutil.which("claude") or os.path.expanduser("~/.local/bin/claude")
    environment = {key: value for key, value in os.environ.items()
                   if key not in ("GH_TOKEN", "GITHUB_TOKEN") and not key.startswith("CLAUDE_PLUGIN_")}
    # An empty gh config is a signed-out gh, so the run can't comment, merge or push.
    environment |= {RUNNING: "1", "COMPOSE_PROJECT_NAME": project, "GH_CONFIG_DIR": os.path.join(scratch, "gh")}
    command = [claude, "-p", PROMPT.format(url=url), "--output-format", "json",
               "--model", os.environ.get("CLAUDE_PLUGIN_OPTION_MODEL") or "sonnet",
               "--permission-mode", "auto", "--strict-mcp-config", "--no-chrome", "--no-session-persistence"]
    process = subprocess.Popen(command, cwd=folder, env=environment, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        out, err = process.communicate(timeout=RUN_LIMIT)
    except subprocess.TimeoutExpired:
        return None, f"The run was stopped after {RUN_LIMIT // 60} minutes."
    finally:
        process.kill()  # does nothing once it has ended
    try:
        answer = json.loads(out)
        report, broken = answer.get("result") or "", answer.get("is_error")
    except ValueError:
        report, broken = (out or err).strip()[-2000:], True
    verdict = VERDICT.search(report)
    if broken or not verdict:
        return None, report or "The run ended without a report."
    return verdict.group(1), report


def clean_up(folder, project):
    """Stop what the run left behind: its processes, then its containers."""
    real = os.path.realpath(folder)
    try:
        # Every process whose working directory is in the clone.
        listing = subprocess.run(["lsof", "-nP", "-w", "-d", "cwd", "-Fpn"], capture_output=True, text=True).stdout
        pid = None
        for line in listing.splitlines():
            if line.startswith("p"):
                pid = int(line[1:])
            elif line.startswith("n") and (line[1:] + "/").startswith(real + "/") and pid != os.getpid():
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass
        label = f"label=com.docker.compose.project={project}"
        if subprocess.run(["docker", "ps", "-aq", "--filter", label], capture_output=True, text=True).stdout.strip():
            subprocess.run(["docker", "compose", "-p", project, "down", "--volumes", "--remove-orphans"],
                           cwd=folder, capture_output=True)
    except OSError:
        pass  # no lsof or no docker here


def comment(verdict, report, head):
    said = verdict or "no verdict"
    if len(report) > COMMENT_LIMIT:
        report = report[:COMMENT_LIMIT] + "\n\n(cut here: the report was longer than GitHub allows)"
    return (f"**`/verify` on {head[:7]}: {said}**\n\n{report}\n\n---\n"
            "Posted by the `verify-prs` plugin. It runs once, when the pull request is opened, "
            "so later pushes aren't covered.\n")


def run(url, dry=False, new_only=False):
    """Returns (verdict, report, head), or None if there was nothing to run."""
    repo, number = URL.fullmatch(url).groups()
    pull = json.loads(output("gh", "pr", "view", number, "--repo", repo, "--json",
                             "number,title,body,state,createdAt,baseRefName,headRefOid"))
    opened = datetime.datetime.fromisoformat(pull["createdAt"].replace("Z", "+00:00"))
    age = (datetime.datetime.now(datetime.timezone.utc) - opened).total_seconds()
    if pull["state"] != "OPEN" or (new_only and age > NEW):
        print(f"{url}: not a new, open pull request, so not run")
        return None
    head = pull["headRefOid"]
    project = re.sub(r"[^a-z0-9]+", "-", f"verify-{repo}-{number}".lower())
    with open(os.path.join(data_dir(), "lock"), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # one at a time: two runs would fight over ports
        scratch = tempfile.mkdtemp(prefix="verify-prs-")
        folder = os.path.join(scratch, repo.split("/")[1])
        try:
            clone(pull, repo, folder)
            verdict, report = verify(url, folder, scratch, project)
        finally:
            clean_up(folder, project)
            shutil.rmtree(scratch, ignore_errors=True)
    for path, short in ((os.path.realpath(folder), "."), (folder, "."), (os.path.expanduser("~"), "~")):
        report = report.replace(path, short)
    print(f"{url} at {head[:7]}: {verdict or 'no verdict'}")
    text = comment(verdict, report, head)
    if dry:
        print(text)
    else:
        subprocess.run(["gh", "pr", "comment", number, "--repo", repo, "--body-file", "-"],
                       input=text, text=True, check=True, stdout=subprocess.DEVNULL)
    return verdict, report, head


def stop(number, frame):
    sys.exit(1)  # unwinds through run(), which stops what was started and deletes the clone


def main(arguments):
    for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(number, stop)
    if arguments == ["hook"]:
        return hook()
    if arguments[:1] == ["run"] and len(arguments) > 1 and URL.fullmatch(arguments[1]):
        run(arguments[1], dry="--dry-run" in arguments[2:])
        return 0
    print(__doc__, file=sys.stderr)
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as error:  # never exit 2 by accident: that would wake the session
        reason = traceback.format_exc() + (getattr(error, "stderr", None) or "")
        print(reason, file=sys.stderr)
        with open(os.path.join(data_dir(), "log.txt"), "a", encoding="utf-8") as log:
            log.write(reason)
        sys.exit(1)
