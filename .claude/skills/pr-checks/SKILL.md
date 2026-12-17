---
name: pr-checks
description: How to verify a change in claude-kit end to end before opening a PR. Covers plugin manifest validation, the private-terms scan, plugin unit tests, and the sanbo start pass on a made-up board. Run it before every PR; the PR's `Verified by:` line reports what it showed.
---

# Verify a change in claude-kit

## Fast checks (every change)
- `claude plugin validate .`: the marketplace manifest lists valid plugins. Passes on `✔ Validation passed`. Under 1 s.
- `claude plugin validate plugins/<name>` for each plugin the change touches: same pass line. Under 1 s each.
- `scripts/check-private-terms.sh`: no employer, client or colleague names, personal paths or account IDs in the working tree. Passes with exit 0 and no output; a "nothing checked" line means `.git/info/private-terms` is missing, so the scan didn't run. The hooks in `scripts/hooks/` (on once `core.hooksPath` points there) run the same check; when it blocks, generalize the text and never edit `.git/info/private-terms`.
- `scripts/test-check-private-terms.sh`: runs the check and the tracked hooks in a scratch repo with a made-up term. Passes when all 41 lines start `ok`, in about 4 s. Clean commits pass even when history the remote holds matches. Any commit the remote lacks is refused when its files, a file name (non-ASCII ones too), its message, its author or committer, or a pushed tag's message or the blob it names carries the term, and what the remote holds is asked of the remote, so a repointed remote with stale tracking refs is no loophole. A GNU-style escape such as `\b` matches file contents, since one grep checks the list and does every match. Binary files (also one whose first NUL comes late), lines that aren't valid UTF-8 (the run goes on after one matches), a Latin-1 byte in the list, CRLF lists and terms with trailing blanks are covered. A list with an invalid regex or no terms refuses every commit and push, while the working-tree check passes with no list. The hooks run from a worktree that lacks `scripts/`. Run it after any change to the check script or the hooks.
- `extras/secrets/kit-secret`: `python3 -m unittest discover extras/secrets/tests` passes when it prints `OK` (about 26 tests, under 10 s). Fake `security`, `gh` and clipboard tools log every argv and environment, so the tests check that a made-up value never reaches an argument list, an environment, a temp file or the output; nothing touches the real keychain or GitHub. Run it on `/usr/bin/python3` too.
- The version rule in `CLAUDE.md`: `python3 -c "import json;print(json.load(open('.claude-plugin/marketplace.json'))['version'])"` prints a three-part number higher than the one on `origin/main` (`git show origin/main:.claude-plugin/marketplace.json`), and `grep -rhE '^  version:' plugins/*/skills/*/SKILL.md` prints only lines of the form `version: "X.Y.Z"`. The PR body names the tag `v<version>`.
- A plugin with a `tests/` folder (today, `kit-setup`, `manuscript`, `sanbo`, `setup-check`, `speaker-prep`, `start-task`, `terminal-theme` and `verify-setup`): `python3 -m unittest discover plugins/<name>/tests` passes when it prints `OK`. Under 1 s, except `kit-setup` and `setup-check` (under 15 s), which run `install.sh` into scratch HOMEs. Run `manuscript`'s, `setup-check`'s and `terminal-theme`'s on `/usr/bin/python3` too. `terminal-theme`'s one osascript test runs only on macOS; a change to its window handling also needs a live run against Terminal that opens two test windows and cleans them up.

## End-to-end check: the setup check (`plugins/setup-check`)
- Run `python3 -I plugins/setup-check/skills/setup-check/scripts/setup_check.py report --offline` on the real machine. It is read-only except for its own `~/.claude/setup-check/` folder, and it prints the version rows and drift without a traceback.
- A hook change: start an interactive `claude --plugin-dir plugins/setup-check` from a trusted folder. When something is behind or drifted, the screen shows `SessionStart:startup says: Setup check: …`; otherwise, nothing.

## End-to-end check: the installer (`install.sh`, `installer/`, `starter/`, `extras/zsh/`, `extras/bash/`)
- `python3 -m unittest discover installer/tests` passes when it prints `OK` (about 30 tests, under 15 s). It copies the kit into a scratch HOME and runs `install.sh` there twice for zsh and twice for bash, and never touches the real HOME. Run it on `/usr/bin/python3` too, the 3.9 that ships with macOS.
- A change that could move what an existing user's install writes: run the old installer and the new one into two scratch HOMEs with that user's profile, and compare `~/.claude/settings.json` (as parsed JSON), `~/.claude/CLAUDE.md` with its imports expanded, the links under `~/.claude` and the rc file. Every difference should be on the PR's list of approved differences.

## End-to-end check: a skill change
Load the changed skill in a session (symlink the checkout's skill folder into `~/.claude/skills/`, or `/plugin install` from a local marketplace) and run one prompt from its `evals/` file, or the request its description names. It passes when the skill triggers and does what its SKILL.md says.

## End-to-end check: the manuscript reader (`plugins/manuscript`)
Never commit a real draft, dump or count from one: the fixtures are made up, and real papers stay on the machine.
1. Run `python3 -I plugins/manuscript/skills/manuscript/scripts/draft.py sweep <file>` on one real `.docx` with comments and tracked changes, and on one Google Docs `read_doc` dump (comments included). Each prints JSON with no traceback. The tracked changes and comment threads match the counts Word's Reviewing Pane and the Doc's comment list show. Run `text` in each mode on the same files: accepted mode holds no `[+`/`[-` markers.
2. A change to the skill's instructions: copy a real `.docx` to a scratch folder and run `claude -p "Sweep the draft in <copy> and tell me what's left before we submit. Put the report in your reply only; don't write any file." --plugin-dir plugins/manuscript --allowedTools "Bash(python3:*),Read,Skill" --disallowedTools "Write,Edit"`, with the prompt before the list flags. It passes when the reply names the manuscript skill, its counts match step 1, it groups findings by what to do, and the copy is byte-identical afterwards (`cmp`). It takes about 5 minutes.

## End-to-end check: the sanbo start pass (`plugins/sanbo`)
Never point it at the user's real board, parked list or calendar; the check is read-only and uses made-up topics.

1. `COS_BOARD=plugins/sanbo/tests/sample/board.md COS_TODAY=2026-12-08 python3 -I plugins/sanbo/skills/sanbo/scripts/projects.py --no-sessions` prints the due, past-due, waiting, overhead, Resume notes, parked-list, touch-list, sessions and "don't yet say what they serve" parts with no traceback, and each `L<n>` it gives is the line it names. `… projects.py calendar` prints one event per active Due line.
2. A change to the skill's start pass: in a scratch folder, copy the sample to `board.md` and start `claude --plugin-dir <checkout>/plugins/sanbo` with `COS_BOARD` pointing at the copy and a prompt from `evals/trigger-prompts.json` that starts the day. It passes when the opening is built from live sources (GitHub at least), asks about the past-due deadline, lists the sessions by topic and a candidate touch list with a reason per topic (the sample has no `Touch` line, so it is the day's first start), writes the `Touch` line to the copy, names one next action and asks, gives no full brief unasked, and nothing outside the scratch folder is written. Asking for the brief then gives its three parts (due and meetings by day, waiting on you, sessions) in under 40 lines. Record the line counts and the time each took.

## Needs
- The `claude` CLI and `python3` (stdlib only).

## Known gaps
- No CI. Every check here runs by hand before a PR.
- The board reader has unit tests. The skill's instructions are checked only by the skill-change check and the brief check above.

## Report
End the PR body with: `Verified by: plugin validate (marketplace + <plugins>) and private-terms scan pass; <end-to-end check and what it showed>`, or `none` and why. Once the PR's independent review is done, a `Reviewed by:` line goes just above it: who reviewed, what they found and what was fixed, or `none` and why.
