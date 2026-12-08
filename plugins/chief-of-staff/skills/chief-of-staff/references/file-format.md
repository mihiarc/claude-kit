# The questions file, section by section

Read this before adding to or restructuring a section of the questions file. `scripts/digest.py` and `scripts/archive.py` parse these formats, so keep to them.

- **The cap.** Every line outside Done and Answered is at most 400 characters, table rows and
  fenced commands excepted; `scripts/digest.py` lists the lines over it. A line holds current
  state. When one grows, move its history to the progress list (Where things live, in SKILL.md)
  and keep the line to what is true now.
- **Closing dates are `YYYY-MM-DD`** (Done items, Answered records), because the digest and
  `scripts/archive.py` read them; a closed record with any other date never leaves the file.
- **A date something is due carries its weekday** (`Tue Dec 8`, or `Tue 2026-12-08`); a date
  something happened doesn't (`sent Dec 7`). A line checked against live state ends
  `checked <date>` (`checked Dec 8`); a line that holds only settled state carries none. The
  digest lists, as due or stale, each live line with a weekday date on or before today and each
  whose newest `checked` date is before today.

- **By work type**: every waiting item, grouped under one `### ` subheading per kind of work, so
  the user can pick a day's focus by the kind of work. The template starts with Admin, Writing,
  Building and Research; the user renames or adds subheadings to fit their work. A subheading
  is `### <Name> (<what it covers>)`, or `### <Group>: <Name> (…)` to group several types. Its
  `[type]` tag is the first word of <Name>, after any `<Group>:` (`### Admin (…)` → `[admin]`,
  `### Building: data & science` → `[data]`); the whole name works too (`[data & science]`).
  Open questions carry the same tag in their headings.
- **Waiting on others** and **Someday**: items and question records that are not waiting on the
  user now, because someone else holds the next step or the user set them aside. Items here lead
  with their tag (`- [writing] **Title.** State. Project.`), since they sit under no type
  subheading. A question record moved here keeps its number and stays out of the interview
  until it moves back to Open, by rank.
- **Done**: closed items, newest first, as `- [<type>, done <date>] **Title.** What closed it.
  Project.` Questions close by answering and go to Answered instead. Nothing is deleted. A Done
  item or an Answered record stays in the file for 7 days after it closes, then
  `scripts/archive.py` moves it to the month's archive file beside the questions file.
- **Where things stand**: per active project, a `**Status:**` line (Waiting on you, Blocked,
  In progress or Quiet), a `**Now:**` line and a `**Next:**` line with the next date that matters,
  then plain reference bullets (ids, paths, rollback steps), which the digest leaves out.
  Rewrite it as things change; it's never a log. What happened, and when, goes to the progress
  list.
- **PRs ready to merge**: a table, in merge order, of PRs whose session reports its checks
  passing: repo and number, base, what it does, head SHA, checks (CI at the head, or "no CI"),
  verified by (the PR's `Verified by:` line, or "missing"), reviewed by (who reviewed and what
  was fixed, from its `Reviewed by:` line, or "missing"), what it waits on.
- **Commands for you to run**: commands only the user can run (their credentials, or something
  the harness denies), numbered C1, C2… and never reused. Each says what it does and the output
  to expect. The command sits alone in a fenced block as one line, prefixed with `!` so its
  output lands in this session, with no shell variables. Remove one once its output is in.
