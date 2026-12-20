---
name: pr-checks
description: How to verify a change in claude-kit end to end before opening a PR. Covers plugin manifest validation, the private-terms scan, plugin unit tests, and loading the marketplace and a changed skill in a live session. Run it before every PR; the PR's `Verified by:` line reports what it showed.
---

# Verify a change in claude-kit

## Fast checks (every change)
- `claude plugin validate .`: the marketplace manifest lists valid plugins. Passes on `✔ Validation passed`, or `✔ Validation passed with warnings` when the only warnings are "No version specified": the kit's plugins carry no version on purpose (the version rule in `CLAUDE.md`), so don't add one back. Under 1 s.
- `claude plugin validate plugins/<name>` for each plugin the change touches: same pass line. Under 1 s each.
- `scripts/check-private-terms.sh`: no employer, client or colleague names, personal paths or account IDs in the working tree. Passes with exit 0 and no output; a "nothing checked" line means `.git/info/private-terms` is missing, so the scan didn't run. The hooks in `scripts/hooks/` (on once `core.hooksPath` points there) run the same check; when it blocks, generalize the text and never edit `.git/info/private-terms`.
- `scripts/test-check-private-terms.sh`: runs the check and the tracked hooks in a scratch repo with a made-up term. Passes when all 41 lines start `ok`, in about 4 s. Clean commits pass even when history the remote holds matches. Any commit the remote lacks is refused when its files, a file name (non-ASCII ones too), its message, its author or committer, or a pushed tag's message or the blob it names carries the term, and what the remote holds is asked of the remote, so a repointed remote with stale tracking refs is no loophole. A GNU-style escape such as `\b` matches file contents, since one grep checks the list and does every match. Binary files (also one whose first NUL comes late), lines that aren't valid UTF-8 (the run goes on after one matches), a Latin-1 byte in the list, CRLF lists and terms with trailing blanks are covered. A list with an invalid regex or no terms refuses every commit and push, while the working-tree check passes with no list. The hooks run from a worktree that lacks `scripts/`. Run it after any change to the check script or the hooks.
- The version rule in `CLAUDE.md`: `grep -n '"version"' .claude-plugin/marketplace.json plugins/*/.claude-plugin/plugin.json` and `grep -rhE '^  version:' plugins/*/skills/*/SKILL.md` print nothing. A change that leaves an existing install needing a hand edit after the usual update says so in the PR body.
- A plugin with a `tests/` folder: `python3 -m unittest discover plugins/<name>/tests` passes when it prints `OK`.

## End-to-end check: the marketplace (any change to `marketplace.json`, or a plugin added, renamed or removed)
Make a scratch HOME whose `.claude/settings.json` names the checkout as a `directory` marketplace under `extraKnownMarketplaces` and turns every plugin on under `enabledPlugins`. From a scratch folder run `HOME=<scratch> claude -p hi --output-format stream-json --verbose < /dev/null | grep -m1 '"subtype":"init"'`. It needs no login. It passes when `plugins` in that line lists each plugin of `marketplace.json` as `<name>@claude-kit` with a path in the checkout, and `slash_commands` has their skills once each. Under 10 s.

## End-to-end check: a skill change
Load the changed skill in a session (`claude --plugin-dir <checkout>/plugins/<name>`, which replaces the installed copy for that session) and run one prompt from its `evals/` file, or the request its description names. It passes when the skill triggers and does what its SKILL.md says.

## Needs
- The `claude` CLI and `python3` (stdlib only).

## Known gaps
- No CI. Every check here runs by hand before a PR.

## Report
End the PR body with: `Verified by: plugin validate (marketplace + <plugins>) and private-terms scan pass; <end-to-end check and what it showed>`, or `none` and why. Once the PR's independent review is done, a `Reviewed by:` line goes just above it: who reviewed, what they found and what was fixed, or `none` and why.
