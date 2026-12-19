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

**How far to trust it.** It was written down from one trial on one app, then tried once on a
second. Treat it as a starting point. Where a step doesn't fit the app in front of you, say so,
and do what serves the step's reason.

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
  may live. With nothing said, ask before copying any real data.
- **Where pages for the user go**: with nothing said, a local file.
- **What the user has already decided** about the app. Keep it aside until the jobs are done
  (step 5).

Change nothing in the app or its repo. Keep the copy's scripts, notes and screenshots in a folder
of your own, outside the repo unless the user's rules put them in it.

## 1. The person and their jobs

Name one person, or one role if nobody is named. Pick about three jobs they really do, from what
they and the user have said: their messages, meeting notes, requests, the order their week runs
in. Say where each job came from. If nothing says what they do, ask the user; don't make the jobs
up from the app's menu, because the menu only holds jobs the app already thought of.

Write each job as two things: what sets it off, and what is true when it's done. "A customer rings to
move Thursday's delivery; it's done when the driver's list is right and the customer knows the new
day." "Check the deliveries page" is a screen, not a job.

A good job:

- **Doesn't give away the route.** Don't write it in the app's own labels
  ([Task Scenarios](https://www.nngroup.com/articles/task-scenarios-usability-testing/), NN/g).
- **Crosses screens.** At least one should need two parts of the app.
- **Is work they will keep doing.** Ask if a part of their business is on its way out.

Tell the user the person and the jobs before you start, in a few lines. If the jobs come from the
person's or the user's words, go on without waiting: take the plain reading of anything unclear,
and list it with the questions in step 5. Stop and ask only when you would have to make a job up.

## 2. A safe copy

Real data teaches more than made-up data, because it has gaps, long names and half-filled records
that nobody would think to invent. So where real data exists and the user allows it, work on a copy
with every private detail replaced. Where there is none, or copying isn't allowed, use made-up data,
and say in the findings that the data was made up.

**Read `references/safe-copy.md` before touching a database.** The short version:

- Never work on the live app, or on a database someone else is using.
- List every column of every table as private or safe. One that isn't on the list stops the run.
- Private is far more than contact details: birth dates, health answers, guardians, signatures,
  sent messages, and facts stored as a code, a yes or no, or a link.
- A separate check, built from the real values and not from your list, passes before the app is
  opened on the copy.
- Email, texts, payments and calendars are switched off.
- The starting state is saved, so every run starts from the same place.

Then make sure each job has something to work on. If it needs a session today or an unpaid
bill and the copy has none, add a few invented rows, and write down which.

## 3. Do the jobs

**Before reading any code.** Don't open the app's source, design docs, or the notes of anyone
who reviewed it, until all the jobs are done. Once you know where something is, you can't find
out whether they could have found it. What you may read is what it takes to run the app: the
README's setup part, the example settings file, the database's columns. A repo's CLAUDE.md often
describes every screen, so look up only its lines on running the app.

If this session already knows the app, or had to read a lot to run it, give the jobs to a fresh
subagent: the person, the jobs, the address and the sign-in, this step and the next, and none of
what you know. Start it outside the app's repo, so that the repo's CLAUDE.md isn't loaded.

**Work in a real browser at two sizes**, with the widths the user names or 1280 wide for desktop
and 390 × 844 for the phone. Do each job at both. Begin where the person begins: the home screen,
signed in as them, with their rights and not an administrator's.

**Look at what they would see.** Choose each step from a screenshot of the visible part of the
page, scrolling as they would. A browser tool's text snapshot lists everything on the page,
including what is far below the fold or cut off on screen; use it to click, not to decide.

**Write the notes as you go**, in a file. Written afterward, they come out smoother than it was.
For each step:

- What you expected, before you clicked.
- What happened, if it was something else.
- Where you hesitated: more than one thing looked right, or nothing did.
- Where you backtracked or lost your place.
- What you had to remember from one screen to the next, or write down, or type again.
- A screenshot, when the screen is part of the point.

Since you don't hesitate the way they do, count what can be counted: screens, taps, things typed,
wrong turns, facts carried, and how far down the phone's screen the thing they came for starts.

**When you're stuck**, write down what you tried, in order. If there is no way to do it, that is a
finding. Take the shortest way round it and go on with the rest of the job as if it had worked.

**Note bugs, don't chase them.** One line each in a list of their own.

The questions come from the cognitive walkthrough, which asks at each step whether the person
would try for the right result, notice the action, connect it to what they want, and see that it
worked ([Evaluate Interface Learnability with Cognitive
Walkthroughs](https://www.nngroup.com/articles/cognitive-walkthroughs/), NN/g). It differs in one
way: a walkthrough follows a correct path written in advance, and here you find the path, because
not finding it is the result you're after. The evidence habits (notes as you go, a screenshot per
finding, no source code) are from the `dogfood` skill in
[agent-browser](https://github.com/vercel-labs/agent-browser), which looks for bugs.

## 4. Three questions for each screen

When a job is done, go back over each screen it passed through:

1. **What is this person doing here?** In their words, not the page's title.
2. **Where did I hesitate?** From the notes.
3. **What could go?** Anything on the screen that no job used, or that says the same thing twice.

Then look across the screens, which is where this routine earns its time. What is true of many of
them? The same gap on six screens is one finding, and it matters more than any one screen's flaw.

## 5. At most 10 findings

Now read the code, the design docs, and what the user has already decided. Use them to name each
finding's likely cause, and to drop or mark any finding that would reopen a decision. If the
jobs show that a decision is costing the person something, say so and leave it in force.

**Patterns across screens come first**, then single-screen flaws. Within each, rank by what it costs
the person: how often the job comes up, how hard the problem is to get past, and whether they would
learn their way round it or hit it every time ([Severity Ratings for Usability
Problems](https://www.nngroup.com/articles/how-to-rate-the-severity-of-usability-problems/), NN/g).
Stop at 10: a longer list hands the sorting back to the user. Fewer is fine.

Each finding has:

- What gets in the way, in one sentence about the person.
- The job and the width it came from, and the counts.
- Its screenshot, from the safe copy only.
- The likely cause, and how sure you are.

Beside them, put: the three jobs and whether each could be finished, what already works well
(so a fix doesn't break it), the bug list, and the questions only the person can answer.

The biggest problem then goes to the user with 2 or 3 directions: that is the `design-flow` skill's
job, so use it if it is installed, and otherwise describe the directions and your lean. Wait for
the user's pick. Don't build from your own findings.

## 6. After the build, the same jobs

Reset the copy to its saved start. Do the same jobs, at the same widths, beginning on the same
screen. Then put before and after side by side: the screenshots in pairs, and the same counts for
both.

- **Compare the shortest route, not your first try.** By now you know the way, so the second run
  would look better even if nothing had changed. Count the shortest route in each version. To
  compare finding the way, use a fresh subagent for the second run as for the first.
- **Say what got worse.** A change that helps one job often costs another a step.
- **Say what happened to the findings you left alone.** Some matter less once the biggest is fixed.
- If there was no "before" run on the old version, do one on it first. Memory of it won't do.

Delete the copy and its screenshots when the user is done with the comparison.

## What came from where

Most of this is from the first trial: the copy, the jobs before code, both widths, the running
notes, the cap on findings, and the same jobs after. Four parts are reasoning that the trial
didn't test: choosing steps from the screenshot and not the text snapshot, giving the jobs to a
fresh subagent, comparing shortest routes, and planting a real value to test the copy's check. If
one of them doesn't earn its time, tell the user.
