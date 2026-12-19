---
name: app-ux-walkthrough
description: Use an app as one named person who depends on it (a coach, an office manager, a client running their business in it), not as a first-time visitor. Do about three of that person's real jobs from start to finish, on a safe copy of the data, at desktop and phone width, before reading any code. Bring back at most 10 findings about where they would hesitate, backtrack or have to remember something, and do the same jobs again after a build for a before and after. Use when the user says "use the app as the coach would", "walk through it as the client", "do her Monday in it and tell me what gets in the way", "can he actually finish a job in this", "how do the parts fit together for the person running it", or wants the jobs redone after a change. Not for finding bugs or checking that a change works (a QA or verify skill), judging how a screen looks (a design critique), an accessibility audit, writing a guide for users, or showing design options (design-flow).
metadata:
  author: mihiarc
---

# app-ux-walkthrough

Checks and reviews tend to look at one screen at a time, so they miss what happens between
screens, where a person has to find the next step, carry something in their head, or get back to
where they were. This routine looks there, by doing a whole job as the person who has to do it.

**How far to trust it.** It comes from one trial on one app, and two runs of one job on a second app
with made-up data. The safety gate, comparing shortest routes, and planting a name to test the check
haven't been tried on an app yet. Where a step doesn't fit yours, say so, and do what serves its reason.

**What it can't tell you.** You aren't the person. You read a whole page at once, don't tire and
don't forget, so you will miss things that stop them, and some of what you report won't bother
them. Each finding is a guess with evidence, to be checked with them. It doesn't replace watching
them work ([Synthetic Users](https://www.nngroup.com/articles/synthetic-users/), NN/g: "treat
them as hypotheses that need testing").

The steps:

1. Settle who the person is and about three of their jobs.
2. Get a safe copy, and check it before you open the app.
3. Do each job at both widths, before reading any code, and write notes as it happens.
4. Ask three questions of each screen.
5. Bring at most 10 findings, and wait.
6. After the build, do the same jobs from the same start.

## Where things come from

Read the user's CLAUDE.md and the task's record for these, and ask once for what is missing:

- **The person**: who they are, what they run with the app, which device is in their hand.
- **What data may be used**: which database may be copied, what is confidential, and where a copy
  may live. Copying real data needs the user's clear yes.
- **Where pages for the user go**: with nothing said, a local file.
- **What the user has already decided** about the app. Keep it aside until the jobs are done
  (step 5).

**If the user is away**, post what you would have told them and go on, up to the findings. One thing
you can't assume is permission to copy real data: with no answer, use made-up data.

**Keep a running list, from step 1, of what you skip or do differently.** It goes in the findings.
Written from memory at the end, it comes out short.

Change nothing in the app or its repo. Keep the copy's scripts, settings, notes and screenshots in
a folder of your own outside it.

## 1. The person and their jobs

Name one person, or one role if nobody is named. Pick about three jobs they really do, from what
they and the user have said: their messages, meeting notes, requests, the order their week runs
in. Say where each job came from. If nothing says what they do, ask the user; don't make the jobs
up from the app's menu, because the menu only holds jobs the app already thought of.

Write each job as two things: what sets it off, and what is true when it's done. "A customer rings
to move Thursday's delivery; it's done when the driver's list is right and the customer knows the
new day." "Check the deliveries page" is a screen, not a job.

A good job:

- **Is one thing.** One event and what it takes to deal with it. Three parents writing in are
  three jobs, even in one evening.
- **Doesn't give away the route.** Don't write it in the app's own labels
  ([Task Scenarios](https://www.nngroup.com/articles/task-scenarios-usability-testing/), NN/g).
- **Crosses screens.** At least one should need two parts of the app.
- **Is work they will keep doing.** Ask if a part of their business is on its way out.

Tell the user the person and the jobs before you start, in a few lines. If the jobs come from the
person's or the user's words, go on without waiting: take the plain reading of anything unclear,
and list it with the questions in step 5. Stop and ask only when you would have to make a job up.

## 2. A safe copy

Real data teaches more than made-up data, because it has gaps, long names and half-filled records
that nobody would think to invent. So where it exists and the user has said yes, work on a copy with
every private detail replaced. Otherwise use made-up data, and say so in the findings.

**Read `references/safe-copy.md` before touching a database.** Sections 1 to 4 are for real data, the
rest for both kinds. With either:

- **Use a database of its own**, with its own name, that nobody else uses. Never the live one.
- **Every script that writes checks the name of the database it's connected to first**, and refuses
  any other. That includes filling, replacing, restoring, and planting a name to test the check.
- Make sure each job has something to work on. If it needs an unpaid bill and there is none, add a
  few invented rows and write down which. A finding that only shows because of one says so.
- Save the starting state, and try the command that goes back to it.

With a copy of real data as well:

- Read the source through a read-only connection.
- List every column of every table as private or safe. One that isn't on the list stops the run.
- Private is far more than contact details: birth dates, health answers, guardians, signatures,
  sent messages, photos, and facts stored as a code, a yes or no, or a link.
- A separate check, built from the real values and not from your list, passes in all four parts.
- Delete the copy, its dumps and any second copy when the check fails for good, when the run is
  abandoned, and after the comparison in step 6.

### The safety gate

Nobody opens the app for a job until this has passed. It tests the app as it is running now. A
settings file, a page title or someone's word only says how it was meant to run. Write each result
in the notes, and later in the findings:

1. **The app is on the copy.** Request a page without looking at it, ask the database server which
   database the running app is connected to, and write down the name it gives. The app connects to
   that one and no other. Section 5 of `references/safe-copy.md` says how.
2. **The copy is clean**, if it came from real data: the check passed, in all four parts, on the copy
   as it is now.
3. **Outgoing services are off** in the running app: email, texts, payments, calendars. Confirm it
   from the settings the process really has, by name and never by value.

If 1 or 2 fails or can't be confirmed, don't open the app. If 3 can't be confirmed for a service,
the **last-button rule** holds: stop short of any action that could use it, and say so.

## 3. Do the jobs

### Before they start

**Read no code** until all the jobs are done: no source, design docs, or notes of anyone who
reviewed the app. Once you know where something is, you can't find out whether they could have
found it. You may read what it takes to run the app: the README's setup part, the example settings
file, the database's columns, and CLAUDE.md's lines on starting it, but no more of CLAUDE.md, which
often describes every screen.

**Whoever set up the data doesn't do the jobs**, because they know the answers. Start a fresh
subagent outside the app's repo, so that the repo's CLAUDE.md isn't loaded. Give it:

- the person, the jobs, the address and the sign-in
- the folder for its notes and screenshots
- the command that resets the data, to run and not to read
- which services the last-button rule holds for
- "Doing them" below and step 4, word for word

Leave out what you know: the right answers, the rows you added, any hint that something is missing.
Afterward, check what it wrote against its screenshots, and mark anything you noticed and it didn't.
If you can't start one, do the jobs yourself and say in the findings that you knew the data.

**Don't start until** the user has been told the person and the jobs, the starting state has been
saved and restored once, and the safety gate has passed.

### Doing them

**First, save a test line to the notes file and a screenshot to the folder.** If saving is blocked,
keep the notes in your messages as you go, and say so. In the notes, keep a running list of anything
you skip or do differently. Read no code, and change nothing but what the jobs change.

**Work in a real browser at two sizes**: the widths you were given, or 1280 wide for desktop and 390
× 844 for the phone. At each, measure the page's width (`window.innerWidth`) and write it down. Some
tools can't narrow their window (Claude in Chrome may not), and a phone run at desktop width is a
desktop run. Use a tool that sets the page's size.

**Do every job, all of it, at both**, beginning with the size the person uses most, and reset the
data in between. The second time you know the way, so it shows what fits and what is missing at
that size, not whether they would find it. Begin at the home screen, signed in as them. If nobody
knows their rights, take the role that sounds like theirs and not the owner's, and ask.

**Look at what they would see.** Take one step at a time. Choose it from a screenshot of the visible
part of the page, scrolling as they would, and only then take the text snapshot to click: a snapshot
lists everything, even what is far below the fold. Don't look in the database to see whether
something worked. If the screen doesn't tell you, it doesn't tell them.

**Write the notes as you go.** Written afterward, they come out smoother than it was. For each step:

- What you expected, before you clicked, and what happened if it was something else.
- Where you hesitated: more than one thing looked right, or nothing did.
- Where you backtracked or lost your place.
- What you had to remember from one screen to the next, or write down, or type again.
- A screenshot, under a name that says what it shows.

You don't hesitate the way they do, so count what can be counted: screens, taps, things typed, wrong
turns, facts carried, and how far down the phone's screen the thing they came for starts. Count what
you did. Working a count out from the page's code or the data isn't doing the job.

**When you're stuck**, write down what you tried, in order. If there is no way to do it, that is a
finding. Take the shortest way round it and go on as if it had worked.

**Stop at the last button** for any service you were told isn't confirmed off.

**Note bugs, don't chase them.** One line each in a list of their own.

## 4. Three questions for each screen

When a job is done, go back over each screen it passed through, and add three short answers per
screen to the notes:

1. **What is this person doing here?** In their words, not the page's title.
2. **Where did I hesitate?** From the notes.
3. **What could go?** Anything on the screen that no job used, or that says the same thing twice.

Then look across the screens, which is where this routine earns its time. What is true of many of
them? The same gap on six screens is one finding, and it matters more than any one screen's flaw.

## 5. At most 10 findings

Now read the code, the design docs, and what the user has already decided. Use them to name each
finding's likely cause, and to drop or mark any finding that would reopen a decision. If a decision
is costing the person something, say so and leave it in force.

**Patterns across screens come first**, then single-screen flaws. Within each, rank by what it costs
the person: how often the job comes up, how hard the problem is to get past, and whether they would
learn their way round it or hit it every time ([Severity Ratings for Usability
Problems](https://www.nngroup.com/articles/how-to-rate-the-severity-of-usability-problems/), NN/g).
Stop at 10: a longer list hands the sorting back to the user. Fewer is fine.

Each finding has:

- What gets in the way, in one sentence about the person.
- The job it came from, the size or sizes it was really seen at, and the counts.
- Its screenshot, from the safe copy only.
- The likely cause, and how sure you are.

Beside them, put:

- the jobs, and whether each could be finished
- what already works well, so a fix doesn't break it
- the bug list, and the questions only the person can answer
- **the safety gate's results**, and where the copy is if it still exists
- **what was skipped or done differently**, from both running lists, checked against steps 1 to 4: a
  step left out without a word makes a finding look better supported than it is

The biggest problem then goes to the user with 2 or 3 directions and your lean. Showing them is the
`design-flow` skill's job: use it if it is installed and the user is there to pick. Otherwise
describe each direction in a line or two and say that showing them comes next. Then stop. Don't
build from your own findings.

## 6. After the build, the same jobs

Reset the copy to its saved start. If the build changes the database, apply that, list any new
column and rerun the check. **Then run the safety gate again**: a new build can bring its own settings.
Do the same jobs, at the same sizes, beginning on the same screen, and put before and after side by
side: the screenshots in pairs, and the same counts for both.

- **Compare the shortest route, not the first try.** By now the way is known, so the second run would
  look better even if nothing had changed. To compare finding the way, use a fresh subagent again.
- **Say what got worse.** A change that helps one job often costs another a step.
- **Say what happened to the findings left alone.** Some matter less once the biggest is fixed.
- If there was no "before" run on the old version, do one on it first. Memory of it won't do.

Then delete the copy, as section 7 of `references/safe-copy.md` says. If no build is coming, do it
when the user has read the findings.

## Sources

The questions in step 3 follow the cognitive walkthrough
([NN/g](https://www.nngroup.com/articles/cognitive-walkthroughs/)), except that here the right path
isn't written in advance. The evidence habits are from
[agent-browser](https://github.com/vercel-labs/agent-browser)'s `dogfood` skill.
