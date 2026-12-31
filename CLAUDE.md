# claude-kit

This repo is public. Its plugins are written for how its maintainer works, and others are welcome to read or copy them; nothing is added for their sake. Nothing private goes in: no employer, client or colleague names, no personal paths or account IDs. A specific that can't be public, such as where files live or what is confidential, stays in the maintainer's own CLAUDE.md, and the skill tells Claude to read it from there.

## What earns a plugin its place

1. **One purpose**, said in one line.
2. **A clear on and off.** The README says what changes when it is on and what is gone when it is off. Anything a hook does unasked is named there.
3. **A real use.** It has done a job its maintainer needed, named in the PR that adds it.

Rules don't belong here. Something that is true whenever it comes up, and fits in a few lines, goes in the maintainer's own `~/.claude/rules/`, because a plugin can't ship rules ([docs](https://code.claude.com/docs/en/memory#organize-rules-with-claude/rules/)). A plugin holds a job to run, a role to talk to, or a check that must hold every time.

A plugin carries no instructions for another plugin that may be off. One that can't work without another lists it under `dependencies` in its `plugin.json` ([docs](https://code.claude.com/docs/en/plugins/dependencies.md)).

## Keeping private terms out

A pre-commit and a pre-push hook in `scripts/hooks/` run `scripts/check-private-terms.sh` against `info/private-terms` in the repo's common git dir (`.git/info/private-terms` in the main checkout, shared by its worktrees), a local list of the terms that must never appear here, which git never pushes: one extended regex per line, case-insensitive, with `#` for comments. A fresh clone has neither the list nor the hooks turned on. Before the first commit, write the list (your own CLAUDE.md says where yours is kept), then run `git config core.hooksPath "$PWD/scripts/hooks"` once from the main checkout. The full path keeps the hooks running on branches and worktrees that lack the folder. With the hooks on and no terms in the list, every commit and push is refused. When the check blocks, generalize the text; don't edit the list to get a commit through.

## How the repo is laid out

The kit is a marketplace of plugins and nothing else: no shared rules, settings, installer or shell files. Something that isn't a plugin belongs in the user's own config repo.

Each plugin under `plugins/` has its own `.claude-plugin/plugin.json`, and `.claude-plugin/marketplace.json` lists them all. Check changes with `claude plugin validate .` and `claude plugin validate plugins/<name>`. A hook belongs in its plugin's `hooks/hooks.json`; its command does nothing when the script is missing, because `python3` exits 2 then, which Claude Code reads as "block this tool call". A plugin with a `tests/` folder runs its tests with `python3 -m unittest discover plugins/<name>/tests`.

## Checking a change

There is no CI, so these run by hand before a pull request, along with the validation, private-terms check and plugin tests above.

- **The check script or the hooks changed:** `scripts/test-check-private-terms.sh` passes when every line starts `ok`.
- **`marketplace.json` changed, or a plugin was added, renamed or removed:** make a scratch HOME whose `.claude/settings.json` names the checkout as a `directory` marketplace under `extraKnownMarketplaces` and turns every plugin on under `enabledPlugins`. From a scratch folder run `HOME=<scratch> claude -p hi --output-format stream-json --verbose < /dev/null | grep -m1 '"subtype":"init"'`, which needs no login. It passes when `plugins` lists each plugin as `<name>@claude-kit` with a path in the checkout, and `slash_commands` has their skills once each.
- **A skill changed:** load it with `claude --plugin-dir <checkout>/plugins/<name>`, which replaces the installed copy for that session, and make the request its description names. It passes when the skill triggers and does what its SKILL.md says.
- **No version crept in:** `grep -n '"version"' .claude-plugin/marketplace.json plugins/*/.claude-plugin/plugin.json` and `grep -rhE '^  version:' plugins/*/skills/*/SKILL.md` print nothing.

## The kit's version

The kit's plugins and skills carry no version number: no `version` in a plugin's `plugin.json`, in its marketplace entry or at the top of `.claude-plugin/marketplace.json`, and no `metadata.version` in a SKILL.md. Claude Code then records an installed plugin by the commit it came from, so an install takes every merged change at its next update ("Omit `version`: users track your commits instead", [Release a new version](https://code.claude.com/docs/en/plugins/host-marketplace.md#release-a-new-version)). Don't add one back: once a plugin sets a version, a change that doesn't raise it never reaches an install. This rule answers a miss: every PR used to raise three SemVer numbers, which only Claude Code's updater read, and twice a change that no one else had installed was judged MAJOR (kit 2.2.0, and the first numbering of 2.4.0).

A release is a git tag, `v<MAJOR.MINOR.PATCH>` under [Semantic Versioning 2.0.0](https://semver.org), made by the kit's maintainer when they choose, for instance before syncing a copy that others install from. A PR raises no number and creates no tag. A PR whose change leaves an existing install needing a hand edit after the usual update (the README's "Updating") says so in its body, and the next tag's message lists each such change. `git describe --tags` in a checkout shows the nearest release.

A plugin that is renamed or removed gets an entry in `renames` in `marketplace.json` (`null` for a removal), and entries there are never deleted ([docs](https://code.claude.com/docs/en/plugins/host-marketplace.md)).
