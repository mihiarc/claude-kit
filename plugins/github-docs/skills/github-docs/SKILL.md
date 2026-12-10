---
name: github-docs
description: Load before configuring GitHub (rulesets, branch protection, Actions, organization settings, any `gh api` write) and before answering a question about a GitHub feature, permission or plan ("can a Team org use X?", "is Y available on Free?", "who can change Z?"). Teaches how to read GitHub's own docs exactly instead of answering from memory, and how to settle a plan question the docs leave open. Not for git itself or for general `gh` usage that changes no setting.
metadata:
  version: "1.0.0"
---

# github-docs

GitHub's features, permissions and plan limits change often, and the docs pages don't always agree
with each other. An answer from memory, or from a summarising fetch that drops the plan caveats, is
a guess that sounds sure. Read the page itself, quote it, and say when the sources differ.

## Step 1 — Read the page, exactly

- **Guide pages** (settings, concepts, how-to): fetch the article body as markdown, which keeps the
  exact text for searching:
  `curl -s "https://docs.github.com/api/article/body?pathname=/en/<path>"`, where `<path>` is the
  page's path on docs.github.com without the host. It has returned exact text on the pages tried; it
  is not a documented interface, so when it returns nothing useful, fall back to the HTML page at
  `https://docs.github.com/en/<path>` with its tags stripped.
- **REST reference pages** (`/en/rest/<area>/<page>`): use the HTML page with its tags stripped.
  Some sentences, such as plan caveats on a parameter, appear only there. Example: "`evaluate` is
  only available with GitHub Enterprise" appears on `/en/rest/repos/rules`.
- **Search the saved text with Python `re` or `command grep`.** Claude Code's embedded `grep`
  (ugrep) refuses long bounded repeats such as `.{0,120}` with "exceeds complexity limits".
- **Don't read through a summarising fetch or a small model.** It loses the sentence that says which
  plan a feature needs. Fetch to a file and read the text yourself.

## Step 2 — Quote, don't summarise

Give the sentence as the page words it, the URL, and the date you read it. Paraphrase only after the
quote. A claim with no quote is a claim you haven't checked.

## Step 3 — Name disagreements, and the test that settles them

Read at least two pages for any plan or permission question: the feature's own page and the concept
page ("About …"). When they differ, say so, quote both, and give a test that settles it. Don't
pick a winner by recall.

Example (read 2026-12-10). "Creating rulesets for repositories in your organization" says: "For
customers on GitHub Team or GitHub Enterprise plans you can create rulesets in your organization".
"About rulesets" says in its opening sentence that rulesets apply "to multiple repositories in an
organization for customers on GitHub Team and GitHub Enterprise plans", then: "For organizations on
the GitHub Enterprise plan, you can set up rulesets at the organization level". The settling test:
open the organization's Settings, Repository, Rulesets, or ask the API (`gh api orgs/<org>/rulesets`)
and read its answer.

## Step 4 — The API's answer outranks the docs for plan gates

When a docs page and a live call differ on whether a plan allows something, the call wins. On a
free personal plan, a private repo answers 403 "Upgrade to GitHub Pro or make this repository
public" on rulesets and branch protection (observed 2026-12-10; the REST docs don't list this
response). Report the call, its status and its message.

## Step 5 — Reading protection without admin

`gh api repos/<owner>/<repo>/branches/<branch>/protection` answers 404 to a caller who isn't an
admin, even when the branch is protected (observed 2026-12-10; the REST docs list 404 only as
not found), so a 404 doesn't mean "unprotected". The call
`gh api repos/<owner>/<repo>/rules/branches/<branch>` lists every active rule from repository and
organization rulesets to a caller with read access (the REST docs list Metadata read). Rules in
rulesets set to `evaluate` or `disabled` are not returned.

## Step 6 — Check the local `gh`

Run `gh --version` before relying on a subcommand or flag, and `gh <command> --help` for the flag
itself. When a `gh` subcommand is missing or too old, use `gh api` with the REST page's parameters.

## Report

Answer in this order: the answer, the quoted sentence with its URL and the date read, any
disagreement between pages with the test that settles it, and what you did not check. When the
pages disagree and no test has been run, the first line says "The pages disagree" and names
them; don't open with a yes or no.
