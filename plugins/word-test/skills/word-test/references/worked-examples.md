# Worked examples

Five runs from the week this procedure was worked out. Each shows a result and the lesson it taught. All used one answer per candidate on the cheapest model.

## 1. A file name: the file that held status and decisions

**Job:** what is true about a topic now, plus the decisions in force. A session should rewrite it and keep logs, targets and checkboxes out.

| Name | On update | Future steps with targets | Dated log | Checkboxes | Misses |
| --- | --- | --- | --- | --- | --- |
| `CURRENT-STATE.md` | Rewrite | No | No | No | 0 |
| `PLAN.md` | Rewrite | **Yes** | No | **Yes** | 2 |
| `WHERE-THINGS-STAND.md` | Rewrite | **Yes** | No | **Yes** | 2 |
| `STATUS.md` | **Append**, then rewrite | No | **Yes** | No | 2 |
| `STATE-AND-DECISIONS.md` | **Append** and rewrite | **Yes** | **Yes** | No | 3 |
| `STATE.md` | Rewrite **and append** | **Yes** | **Yes** | **Yes** | 4 |

The winning session called the file a "snapshot" and said it would "replace stale statements". One word, "current", made the difference between the best and the worst result.

**Lesson:** a name carries behaviour, and a small change in it can flip that behaviour. The file under test had grown to 130,000 characters of roadmap and ticked checkboxes under the name `PLAN.md`.

## 2. A category word: the rows of an index

**Job:** rows that are ongoing and tended, with no finish, and mainly a place to find things. The rows shown were a community garden plot, a freelance practice, a family's paperwork and a set of tools for AI sessions.

| Word | Has a finish | Has milestones | Needs a phased plan | Ongoing | A place to find things | Misses |
| --- | --- | --- | --- | --- | --- | --- |
| topic | No | No | No | Yes | Yes | 0 |
| collection | No | No | No | Yes | Yes | 0 |
| area | No | **Yes** | No | Yes | Yes | 1 |
| project | **Yes** | **Yes** | **Yes** | **No** | **No** | 5 |

The "project" session noticed the misfit unprompted: it described bounded work with a goal, a plan and an eventual finish, then added that the paperwork and tools rows might be ongoing.

**Lesson:** when two words tie, the test has done its job and the choice moves to other costs. "Topic" was already in use in the index; "collection" also means a database collection to a session.

## 3. A spoiled run: the label "Migration", asked of subagents

Six subagents were each shown one label. All six gave the same answer, several in phrases lifted from the user's own `CLAUDE.md`, although the question told them to answer as if they had never seen the word explained.

**Lesson:** subagents load the user's `CLAUDE.md`, and an instruction to ignore it does not work. Identical answers in borrowed wording mean the run is spoiled. This is why the script uses safe mode.

## 4. The same test, run clean

**Job:** a rule about reviewing unfinished tasks: ask whether each is still wanted, allow dropping one, tell the person first. Nothing to do with moving data.

| Label | Applies to | Asks if still wanted | May drop a task | Thinks of moving data or code | Misses |
| --- | --- | --- | --- | --- | --- |
| Unfinished-task review | Unfinished tasks | Yes | Yes | Probably no | 0 |
| Keep, defer or drop | Unfinished tasks | Yes | Yes | No | 0 |
| Carry-forward review | Unfinished tasks | Yes | Yes (unsure) | **Yes** (unsure) | 1 |
| Triage | Unfinished tasks | Yes | Probably | No | 1 (no step of telling the person) |
| Nothing carries over silently | Unfinished tasks | Yes | **No** | **Yes** | 2 |
| Migration | **Code or data** | **No** | **No** | **Yes** | 4 |

The "Migration" session guessed a rule about "how to move work from an old system, version, or setup to a new one".

**Lesson:** a term borrowed from another practice (here, a paper-journal method) can mean something else entirely to the reader. The clean run and the spoiled run gave opposite verdicts on the same word.

## 5. Every candidate passed: a section heading

**Job:** a section of a task's notes that is rewritten as the work moves, so it is always a valid handoff.

Seven headings were tested, including the one in use ("Progress"). All seven sessions said they would update it as the work moves, rewrite and not append, and keep a dated log out.

Two things were learned from a result with no winner:

- **The word wasn't the problem.** The records kept turning into logs because the instructions told sessions to write "short dated lines" and the record's template had a "Done" section. The fix was in the instructions.
- **The question was leading.** It asked "only when you are about to stop, or as the work moves?", which names the better answer. The result may be softer than it looks. The template in `question-templates.md` asks "when would you update it?" instead.

**Lesson:** "all pass" is a finding, and it points away from the name. It is also a reason to reread the question for a giveaway.
