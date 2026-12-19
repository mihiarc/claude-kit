# Staff personas beside sanbo: design

Approved 2026-12-17, and revised 2026-12-18 when sanbo became counsel only (the user: "its my thinking partner and the place where i brainstorm and a sounding board"), and again when shoki took the user's work log (the user, 2026-12-18: "Shoki owns the work log"). Four sessions share one record. Each kind of line in it has one writer: the persona that checks the line against its source, since that persona rewrites the line when the source moves and removes it when it is done. A line with no live source (`Serves`, `Outcome`, `State`, `Resume`, `Decide`, `Parked`) records what the user said, so sanbo, which holds the thread with the user, writes it. Two writers stand outside the personas: any session acting on the user's word, and a session writing its own lines: a task session its `Session` line, and any session its progress line (Sharing one record).

Fukukan, sanbo as counsel, hisho and shoki are built; the board view is not yet. Each persona is built as its own task, in the order under "Build order".

## The four personas

| Persona | Jobs | Line kinds it writes | Live sources it reads | Session · who reports to it |
| --- | --- | --- | --- | --- |
| **sanbo** 参謀, counsel, the user's thinking and brainstorming partner | Thinks problems through with the user: brainstorming, weighing options, synthesis, a view of its own and ideas offered unasked. Catches up on what the user did and decided elsewhere, at each start and at each return, and opens with where they left off. Holds each task against its goal. Keeps each topic's Resume note. Weighs the decisions waiting on the user, records answers, and settles from recorded decisions. Parks side thoughts. | Board: `Serves`, `Outcome`, `State`, `Resume`, `Decide`, `Parked` · progress: `Decided`, `Settled` · the parked list · a state file's decisions in force | None. It reads the record and the user's own words in their Claude Code sessions (the catch-up). | `sanbo` · the staff report milestones and questions to it |
| **fukukan** 副官, adjutant | Dispatches tasks (start-task). Steers sessions and relays answers to them. Gets each PR its independent review. Merges on the user's word. Chases stalled sessions. Wraps up finished tasks (wrap-up-task) and hands each to shoki. | Board: `Session`, `Where`, `You`, `Run`, `Checked fukukan` · progress: started, merged, wrapped up | GitHub PRs and issues; running sessions and their logs; task records | `fukukan` · the task sessions it launches |
| **hisho** 秘書, secretary | Keeps deadlines and the optional deadline calendar. Finds replies owed. Follows up what others owe. Reads meeting notes for asks and dates. Drafts messages to people (human-handoff), sent on the user's word. Answers status and gives the full brief. These are the parts of the work the user least enjoys, so they reach the user when they open hisho, done as far as hisho can take them; it will reach out on its own only for what is urgent and important and hard (a hard deadline in its window, or a reply owed tagged hard), as "What is at risk" below says; that outreach is a later build (the user, 2026-12-18: "Later PR"), and until it lands the at-risk items reach the user at sanbo's start and when they open hisho. | Board: `Due`, `Owed to <person>`, `Waiting on <person>`, `Checked hisho` · progress: met, moved, sent, arrived | Mail, Slack, calendar and the deadline calendar, the meeting notes the user's CLAUDE.md names, GitHub milestone due dates | `hisho` · none |
| **shoki** 書記, clerk | Records each task fukukan hands over as it closes: its result, outputs and evidence. Keeps the user's work log, the one record of their finished work with their role in it: a weekly sweep of their sources into draft entries, praise quotes, and the weekly review where the user confirms or corrects the week's drafts. Drafts a project's closing as a log entry. Keeps the progress list's format. Draws the view of finished work, by goal, on request. | Board: `Checked shoki` · progress: `Result` · the work log (its own writer, `worklog.py`) · a state file's "what is true now" · the view of finished work, a local page regenerated and never edited | Fukukan's hand-over of each closed task. The record: the progress list, task records before they are cleared, the `Serves` and `Outcome` lines. For the sweep: the user's commits, PRs and releases, calendar, chat, sent mail, documents and session transcripts. | `shoki` · fukukan, with each task it closes |

`Owed to <person>` and `Checked <persona>` are new kinds of line. `You` keeps its name and narrows to work waiting on the user: a PR to review or merge, or a session's output to judge. A reply, a call or a comment owed to a person becomes `Owed to <person>`, which pairs with `Waiting on <person>`. `Waiting on <person>` covers what a person owes by mail, Slack or a meeting. A PR review or an issue answer someone else owes stays in GitHub, where fukukan reads it, with no board line.

The user's day starts from what they want to work on, not from chores, so no persona ranks chores into a next action. Sanbo opens with where the user left off and asks what's on their mind; what is urgent and important is the one tracking item that reaches them unasked, in sanbo's opening, with hisho's start check reading the threads its lines name first (the user, 2026-12-18: "Yes, those threads").

**What is at risk: the four quadrants** (the user's word, 2026-12-18: "great idea. lets implement the 4 quadrants"). Something is at risk when it may slip and slipping costs someone. Urgency comes from a deadline's date, how hard it is (hard, firm or soft, by what lateness costs, in real-time computing's terms) and who set it (who can move it, and so what a flag asks). Importance is the user's own priority, `high` or `low`, which only the user sets: the writer refuses a priority without `--word`. The urgent and important reaches the user; urgent and low priority is a chore, handed off; important and not urgent is sanbo's ground; neither is proposed for dropping (Covey's urgent and important matrix, 1989, after Eisenhower). The rule is in sanbo's SKILL.md, Judging what is at risk; hisho keeps the deadlines and their tags, and, once its outreach is built, will reach out on its own only for an urgent and important item whose deadline is hard, or an `Owed to` line tagged hard; everything else urgent reaches the user when they open hisho or start sanbo.

## Sharing one record

Four sessions can share the board, the progress list and the parked list safely, provided every write goes through one writer script that takes a lock. A test showed the difference: 4 processes each made 200 edits to one file at once.

| Write method | Edits kept |
| --- | --- |
| Read the file, change it, write it back, no lock (how a scripted edit works today) | 201 of 800 |
| The same, inside an advisory lock (`flock`) | 800 of 800 |
| Append one line per `write` call | 800 of 800 |

The first row is a **lost update** (Berenson et al. 1995, phenomenon P4): two writers read the same file, and the second write discards the first. The test forced contention far above what four sessions produce, but the failure is silent when it happens. So the record has three rules.

- **One writer per kind of line.** This applies the single-writer principle (Thompson 2011), stated for threads of execution, to kinds of line: each item of data is changed by one owner. Line ownership prevents two personas from writing the same line, and the lock prevents two writes to the same file from colliding.
- **Two exceptions, both outside the personas.** These are the only writers besides a line's owner, and neither is a persona acting on its own.
    - **The user's word writes anywhere.** Any session acting on the user's word may write any kind of line, citing the words: `(<user>, "<words>")`. A rule changed in a project session then takes effect at once, with no persona running. An `Outcome` line written at dispatch is one such write, since the user gives the outcome.
    - **A task session writes its own task's lines**: its `Session` line and its progress line, under the owner's rules, so its report waits on no persona. Any other session writes its own progress line the same way.

  The owner reads such a line at its next run and keeps to it.
- **Every write goes through the writer script.** It locks the file, asserts that the anchor it replaces occurs exactly once, refuses a kind of line that the writer doesn't own (unless it cites the user's word or is the task's own line), writes a temporary file and renames it over the original, and keeps a backup. The Edit and Write tools don't take the lock, so a hook refuses them on the record's files.

Each fact keeps one home. The board points to live sources (a repo, a thread, a task's record folder) and never copies them. A question's full record stays in the asking task's progress record, a decision in force stays in its state file, and an issue stays in GitHub. A state file has two owners, one per section: sanbo writes the decisions in force, and shoki writes what is true now. A project's closing is one entry in the user's work log, drafted by shoki and confirmed by the user in the weekly review, so finished work has one record.

The two views, the board and finished work, are drawn from the record, regenerated whole each time and never edited (Seeing the board, below).

## Freshness

Sanbo reads no live source and asks for no check at its start. Status comes from the persona that owns it when the user asks for it: hisho, which asks fukukan for its part. The one live read at sanbo's start is hisho's start check, run by a helper on the threads the urgent lines name.

- **Each staff persona stamps its own check.** When it reads its sources, it rewrites its own line: `Checked <persona>: <YYYY-MM-DD HH:MM> · <the sources read>`. In the same pass it fixes its own lines that the sources contradict and sends the history to the progress list.
- **A check is fresh until its freshness lifetime runs out, then stale.** These are the terms of HTTP caching (RFC 9111, §4.2), applied here to a persona's check in place of a cached response. The freshness lifetime is a setting in the user's CLAUDE.md, one per persona. With no setting, the freshness lifetime is 6 hours, or 192 for shoki, whose sweep is weekly.
- **Asking for a check.** Sanbo sends the persona a message when it is running, and otherwise launches it in the background with a check prompt. The persona fixes its own lines and replies in at most 10 lines. Sanbo goes on without a slow check and says which part is still coming, as it does today.
- **A persona the user opens directly** checks its sources first when its own `Checked` line is stale, by the same rule.

## Seeing the board

Any session shows the board on request ("show me the board", "show me this topic"). The shared script draws it as a page and opens it. The page is regenerated whole each time and never edited, so it is a picture of the record, not a second copy.

- **What it shows:** one card per topic, its lines grouped by kind, with what waits on the user first and past-due dates marked. Each persona's `Checked` time is shown and a stale one is marked, so the page says how current each part is. The page also shows when it was drawn.
- **A second view, finished work:** the work log's entries by goal, weeks inside each, drawn by shoki as a local page (the log stays on the user's machine, so this view is never an artifact).
- **Where it goes:** an artifact page, private to the user until they share it, republished whole on each request so its link stays the same. Each republish keeps the earlier versions in the page's history, so whatever confidential detail the board holds stays in that history too. A user whose CLAUDE.md keeps the board off hosted services gets a local HTML file instead.
- **Changing what it shows:** tell any session in words. The page has no edit controls, since every write goes through the writer script.
- **Owner:** the board view is a read command of the shared script, which any session runs, since drawing writes nothing to the record. The view of finished work is shoki's.

Sanbo's rule stays in force: nothing the user must know waits in the page, and the opening and the brief still come in chat.

## Working from a project session

A session in a project folder reaches the staff in one of three ways, depending on what it needs.

| Need | How | Example |
| --- | --- | --- |
| Information from the record | Read it through the shared script, which writes nothing. One command gives one topic's lines and each persona's `Checked` time. | "What's due on this project, and what waits on me?" |
| A change the user asks for | Write the line through the writer script, citing the user's words. No persona needs to be running. | "Move the methods deadline to Friday." |
| Work that only a persona does | Message the persona by name. When it isn't running, launch it in the background with the request. It replies to the asking session's name. | "Ask hisho to draft a reply to the co-author." "Have fukukan start a task for the rerun." |

- **How the session knows:** a short staff skill in the plugin, which any session loads. It names each persona, its jobs and these three ways. Its description triggers when the user names a persona or asks for one of their jobs. Like board.md, it is a shared reference: the first build writes it, and each persona's build adds that persona's entry.
- **Tasks a project session starts:** start-task writes the task's `Session` line on the user's word, and the task reports to the project session, as today. Fukukan finds it at its next check of the sessions.
- **Open for the build:** two sessions could launch the same persona at once. The launcher checks the session list first, and the build tests whether a second launch under a name already in use is refused.

## Every job and line kind has one owner

Sanbo's jobs (SKILL.md, its opening paragraph and its sections) become the rows below, split wherever a job has parts with different owners. Each row has one owner, and so does each kind of line in the second table. The two exceptions under "Sharing one record" are the only other writers.

| Job | Owner | Note |
| --- | --- | --- |
| Thinking problems through with the user | sanbo | Brainstorming, weighing options, synthesis |
| Catching up on what the user did and decided elsewhere | sanbo | A helper at each start, and at each return; the record and the user's own words, no live source |
| Checking GitHub and the sessions | fukukan | |
| Checking mail, Slack, calendar and meeting notes | hisho | GitHub milestone due dates too |
| Opening with where the user left off | sanbo | No status report; the urgent and important quadrant is the one exception |
| Judging what is at risk (the four quadrants) | sanbo and hisho | gather sorts the board's deadlines and replies; the catch-up adds what the dates can't show; priority is the user's word only |
| Giving status and the full brief, on request | hisho | Chores reach the user when they open hisho |
| Holding each task against its goal | sanbo | start-task applies the topic gate wherever a task starts; sanbo reads milestones from the records |
| Keeping each topic's Resume note | sanbo | |
| Interviewing the user | sanbo | |
| Settling from recorded decisions | sanbo | |
| Deadlines and the deadline calendar | hisho | |
| Dispatching tasks | fukukan | |
| Steering sessions: relays, reviews, merges | fukukan | |
| Wrapping up a finished task | fukukan | Clears a task's record only once shoki has recorded its result |
| Recording a closed task's result | shoki | |
| The work log: the weekly sweep, praise, the weekly review | shoki | The user confirms each entry; the sweep writes drafts only |
| A project's closing | shoki | A work-log entry, confirmed in the weekly review; sanbo then takes the `Outcome` line off the board |
| Keeping the progress list's format | shoki | |
| Keeping the board's format (board.md) and the staff skill | sanbo | Shared references; each build adds its own kinds and entry |
| Drawing the board view | any session | A read command of the shared script; writes nothing |
| Drawing the view of finished work | shoki | |
| Parking side thoughts, and the reflections | sanbo | |
| Counting overhead | hisho | Each owner marks its own lines `(overhead since …)`; the count comes with status |
| Proposing automation for recurring overhead | sanbo | As an idea |
| The opening | sanbo | From the catch-up, the board and hisho's start check |
| The full brief | hisho | From its check and fukukan's |

| Line kind | File | Owner | Note |
| --- | --- | --- | --- |
| `Serves` | board | sanbo | |
| `Outcome` | board | sanbo | At dispatch it is written on the user's word, by whichever session dispatches |
| `State` | board | sanbo | |
| `Resume` (Thread, Next) | board | sanbo | |
| `Decide` | board | sanbo | The full question stays in the task's record |
| `Parked` | board | sanbo | |
| `Where` | board | fukukan | |
| `Session` | board | fukukan | A task session may write its own |
| `You` | board | fukukan | Narrowed to work: reviews, merges, outputs to judge |
| `Run` | board | fukukan | |
| `Due` | board | hisho | |
| `Owed to <person>` | board | hisho | New |
| `Waiting on <person>` | board | hisho | |
| `Checked <persona>` | board | each persona | New; one line per persona, written only by that persona |
| `(overhead since …)` mark | any board line | the owner of the line it marks | A mark, not a kind; hisho counts the marked lines |
| `Decided`, `Settled` | progress list | sanbo | |
| Started, merged, wrapped up | progress list | fukukan | |
| Met, moved, sent, arrived | progress list | hisho | |
| `Result` | progress list | shoki | `Closed <project>` is retired: a project's closing is a work-log entry |
| A work-log entry, a praise quote | work log | shoki | Its own writer, `worklog.py`; confirmed only on the user's word |
| A side thought | parked list | sanbo | |
| Decisions in force | state file | sanbo | |
| What is true now | state file | shoki | |

## What leaves sanbo's skill

Sanbo keeps the user's thinking: thinking things through, the catch-up, goals, Resume notes, decisions and parking. Reading the live sources, deadlines, overhead, status and the brief, sessions and closing records leave it.

| Part of sanbo before the staff builds | Goes to | What stays in sanbo |
| --- | --- | --- |
| SKILL.md, Starting a session, step 3 (check the live sources), and brief.md §2 | hisho (calendar, mail, Slack, meeting notes); fukukan (GitHub, sessions) | Nothing |
| brief.md §3, Fix the board | Each owner, for its own lines, during its check | Rewriting Resume notes; the pass, now in the catch-up |
| SKILL.md, Deadlines | hisho | Nothing: a date at risk reaches the user from hisho |
| SKILL.md, Where things live: the deadline calendar setting | hisho | |
| SKILL.md, Where things live: excluded GitHub owners | fukukan, and hisho for milestones | |
| SKILL.md, Dispatching and steering, and all of references/sessions.md | fukukan | Holding a milestone against its why, read from the task's record |
| SKILL.md, When a task closes, and When a project ends | shoki; fukukan keeps the wrap-up steps | Asking "closed, or a new end?" for a project past its end |
| SKILL.md, Keeping the board: "write it when something changes" | Each owner, through the writer script | The board's layout and line formats (board.md) as the shared reference, with an owner per kind |
| SKILL.md, Overhead: marking a line | Each owner, on its own lines; the count to hisho | Proposing automation, as an idea |
| SKILL.md: "The user reads nothing but the chat"; the board "is never shown whole" | Changes: the board view, on the user's request | Nothing the user must know waits only in a page; the opening and brief stay in chat |
| The skill's description | Shortened to the jobs that stay | |

The board's reader, `scripts/projects.py`, stays in the sanbo plugin and gains the `Checked` lines, the two new kinds, and the writer commands. The three new skills sit in the same plugin, beside sanbo, so they share the script and board.md.

## Build order

The order is fukukan (built), then sanbo as counsel (built), then hisho (built), then shoki (built), then the board view. Each build is its own task with its own PR and review. Each removes its part from sanbo in the same PR, so no job has two owners between builds: a job a later build moves stays with sanbo until then.

1. **fukukan, with the shared writer script.** It moves dispatching, steering and wrap-up (references/sessions.md) out of sanbo. It also adds the writer script (the lock, the owner check per kind, the two exceptions), the owner per kind in board.md, the `Checked` lines in `projects.py`, the hook that refuses Edit and Write on the record's files, and the staff skill that project sessions load. It comes first because it is mostly a move onto start-task and wrap-up-task, so it is the lowest-risk place to prove the shared writer. It likely raises sanbo's major version, since an install that dispatches through sanbo would change.
2. **sanbo as counsel.** It gives sanbo its section on thinking with the user, the catch-up (the `gather` read command, the helper and its note) and the opening from where the user left off, and it removes the morning opening and the touch list. The live check, deadlines, overhead and the closing records stay in sanbo only on request, in `references/interim.md`, until hisho and shoki take them.
3. **hisho** (built). It moves mail, Slack, calendar, meeting notes and deadlines out of sanbo, owns `Owed to <person>`, and takes status and the full brief, with the start check at sanbo's start, the four mail jobs (replies owed, what others owe, what arrived, triage by the user's rules) and the meeting setup the user chose on 2026-12-18. It replaces any earlier secretary setup the user keeps. Its outreach when it isn't open is a later build.
4. **shoki** (built). It moves recording a closed task's result out of sanbo and owns the `Result` lines; fukukan's wrap-up hands each closed task to shoki and waits on its `Result` line. On the user's word of 2026-12-18 it also takes the work log, so finished work has one record: the sweep and praise quotes, a weekly review where the user confirms the drafts (the user chose a weekly review over confirming each entry when something uses it), and a project's closing as a log entry, replacing the five-field closing record, which was never used. It draws the view of finished work by goal as a local page.
5. **The board view**: the read command that draws the board as an artifact page, with the `Checked` times. Split from build 1 so each session stays small (the user, 2026-12-17).

## Terms and sources

- **Single-writer principle:** "that item of data should be owned by a single execution context for all mutations." [Thompson, M. (2011, September 22). Single Writer Principle. Mechanical Sympathy.](https://mechanical-sympathy.blogspot.com/2011/09/single-writer-principle.html)
- **Lost update (P4):** T1 reads a data item, T2 updates it, then T1 updates it from its earlier read, so T2's update is lost. [Berenson, H., Bernstein, P., Gray, J., Melton, J., O'Neil, E., & O'Neil, P. (1995). A Critique of ANSI SQL Isolation Levels. Proc. ACM SIGMOD 95, 1–10.](https://arxiv.org/abs/cs/0701157)
- **Fresh, stale, freshness lifetime:** "A 'fresh' response is one whose age has not yet exceeded its freshness lifetime"; a stale one is one whose age has. [Fielding, R., Nottingham, M., & Reschke, J. (2022). HTTP Caching. RFC 9111, §4.2.](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.2)
- **Advisory lock:** the `flock(2)` system call, which locks a file only against other writers that also take the lock.
- **Project, area:** the PARA method's terms, already defined in board.md (Forte 2023).
- **The personas' names:** Japanese titles for staff roles: 参謀 sanbo, staff officer, here counsel; 副官 fukukan, adjutant; 秘書 hisho, secretary; 書記 shoki, clerk.
- **Coined in this design:** the `Owed to <person>`, `Checked <persona>` and `Result` kinds of line, and "the writer script". No established name fits these parts of the board's own format. "Started, merged, wrapped up" and "met, moved, sent, arrived" describe history lines the progress list holds today; they are not new kinds.

## Appendix: the concurrent-write test

Run with `python3 -I race.py` (Python 3, standard library). It prints the three rows of the table under "Sharing one record".

```python
import os, fcntl, time, multiprocessing as mp
N, K = 4, 200

def rmw(path, who, lock):
    for i in range(K):
        if lock:
            fd = os.open(path + ".lock", os.O_CREAT | os.O_RDWR); fcntl.flock(fd, fcntl.LOCK_EX)
        with open(path) as f: text = f.read()
        time.sleep(0.0005)  # the gap between read and write, as in an edit
        tmp = f"{path}.{who}.tmp"
        with open(tmp, "w") as f: f.write(text + f"- {who} {i}\n")
        os.replace(tmp, path)
        if lock: fcntl.flock(fd, fcntl.LOCK_UN); os.close(fd)

def app(path, who, _):
    for i in range(K):
        fd = os.open(path, os.O_WRONLY | os.O_APPEND)
        os.write(fd, f"- {who} {i} {'x'*300}\n".encode()); os.close(fd)

if __name__ == "__main__":
    for name, fn, lock in [("read-modify-write, no lock", rmw, False),
                           ("read-modify-write, flock", rmw, True),
                           ("O_APPEND, one write per line", app, False)]:
        p = f"board-{fn.__name__}-{lock}.md"; open(p, "w").write("# Board\n")
        ps = [mp.Process(target=fn, args=(p, w, lock)) for w in "ABCD"]
        [x.start() for x in ps]; [x.join() for x in ps]
        kept = sum(1 for l in open(p) if l.startswith("- "))
        print(f"{name:32s} kept {kept}/{N*K}")
```
