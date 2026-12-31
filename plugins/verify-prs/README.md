# verify-prs

Runs Claude Code's own [`/verify`](https://code.claude.com/docs/en/skills#run-and-verify-your-app) on each pull request you open in the repos you list, and comments the result on it.

Claude can't start `/verify` itself: it is reserved for the person to type, or for automation they set up. This plugin is that automation.

Install it with the repos to run on, as `owner/name`, separated by commas:

```
claude plugin install verify-prs@claude-kit --config repos=owner/app,owner/site
```

Change the list later under `/config`. With no list it runs on nothing.

## What it does

When Claude runs `gh pr create` in a session on this computer, and the new pull request is in a listed repo, a hook starts a run in the background:

1. It clones the repo into a temporary folder and checks out the pull request there. Your own checkout isn't touched.
2. It runs `claude -p "/verify …"` in that clone, compared with the pull request's own base branch. The run launches the app and uses it, following the repo's `run-<name>` skill if there is one.
3. It comments the report on the pull request from your GitHub account, with the commit it ran on and the verdict: PASS, FAIL, BLOCKED (it couldn't get the app to where the change shows) or SKIP (nothing to run, such as a docs change). A run that ends without a verdict says so.
4. On a FAIL it also wakes the session that opened the pull request, with the report. No other verdict does.
5. It stops what the run started and deletes the clone.

Closing the session stops its run: the run cleans up and posts nothing. Runs wait for each other, so two never fight over a port. One is stopped after 45 minutes.

## What it doesn't do

- **It runs once,** when the pull request is opened. Later pushes aren't checked: type `/verify` for those.
- **It misses pull requests opened anywhere else:** on github.com, in a cloud session, or by you in a terminal.
- **It needs the session to stay open** until the report is posted.
- **It never blocks a merge.** The comment is information, not a required check.

## What a run may do

It runs the pull request's code on your computer, in [auto mode](https://code.claude.com/docs/en/permission-modes.md#eliminate-prompts-with-auto-mode), where a classifier reviews each action and refuses instead of asking. In its clone `gh` is signed out and pushing is turned off, and it loads no MCP servers and no browser extension. Its instructions tell it to use only local services, and never to touch anything already listening on a port. Nothing enforces those two, so list only repos whose code you'd run yourself.

A `verify` skill the repo saved under `.claude/skills/verify/` is taken out of the clone, because it would replace the official one.

Each run uses your Claude plan. The model is `sonnet` unless you set another.

## Run it by hand

```
python3 scripts/verify_pr.py run https://github.com/owner/app/pull/12 --dry-run
```

`--dry-run` prints the comment and posts nothing. Each run's verdict, and any error, goes to `log.txt` in `~/.claude/plugins/data/`, in this plugin's folder.

## Needs

- `python3`, `git`, and `gh` signed in. macOS or Linux.
- Its tests: `python3 -m unittest discover plugins/verify-prs/tests` from the kit's root.
