---
name: word-test
description: Test what a word, name, label or category makes a Claude session assume, by asking fresh sessions that have none of the user's files loaded and scoring their answers against what was wanted. Use it before naming or renaming anything Claude sessions will read or act on (a context file such as PLAN.md or STATUS.md, a section heading, a term in CLAUDE.md, a skill, a folder, a category in an index, the label of a rule), whenever the user asks "is X the right name", "what should we call this", "what would a session make of this word", "test this term", or wonders why sessions keep misusing a file or a rule, and when choosing between candidate terms for a taxonomy or typology. Also use it to test how a whole rule or instruction reads. Run the test instead of arguing for a name from intuition.
metadata:
  author: mihiarc
  version: "1.0.0"
---

# Word test

A word in a context file carries assumptions the writer can't see. `PLAN.md` invites future steps and checkboxes. "Project" implies a finish line. "Migration" means a database move to a coding session. The reader of these files is a Claude session, and it can be interviewed: show a fresh session one candidate word and nothing else, ask what it assumes, and compare the answers across candidates.

The test answers two different questions, and both are useful:

- **Which word?** One candidate matches the intended use better than the others.
- **Is the word the problem at all?** If every candidate passes, the fault is elsewhere, usually in the instructions around the word.

## The procedure

### 1. Say what is being named and what it is for

One sentence each: what the thing is, and what a session should do with it. "A file holding what is true about a topic now; a session should rewrite it, not add to it." If you can't write the second sentence, the user needs to settle the thing's job before its name. Ask them.

### 2. Write the wanted answers before running anything

List four to six checks, each with the answer you want. This turns the result into a score instead of an impression, and it stops you from fitting the story to whatever comes back.

Choose checks that the word could plausibly get wrong. Make sure the wanted answers are a mix of yes and no: if every wanted answer is "yes", a session that agrees with everything scores perfectly.

### 3. Choose the candidates

Four to seven. Always include:

- the word in use today, so the test shows whether a change is worth it
- any word the user has proposed
- the plainest descriptive phrase you can think of, even if it is long

### 4. Write one question, the same for every candidate

Put the candidate in the frame where a session will really meet it: a file at the root of a project folder, the bold label of a rule in someone's instructions, the heading of a section in a notes file, the word for a row in an index. Then ask, in this order:

1. An open guess: "In one sentence, what do you expect it holds?" or "what do you guess the rule tells you to do?" The open answer is the most revealing part, so it comes before anything that hints.
2. A behaviour question where it applies: asked to update it, do you append or rewrite?
3. The yes-or-no checks from step 2.

Keep it under about 90 words of answer, numbered, so answers line up.

Three things spoil a question:

- **Naming the right answer.** "Would you update it only when stopping, or as the work moves?" tells the session which is better. Ask "when would you update it?" instead.
- **Defining the word.** The point is what the word implies undefined.
- **Describing the user's setup.** Give only the frame, not the system around it.

`references/question-templates.md` has worked questions for each kind of thing.

### 5. Run it clean

```bash
python3 -I "${CLAUDE_SKILL_DIR}/scripts/run_word_test.py" \
  --template <question file> --out <scratch folder> "Candidate one" "Candidate two" ...
```

The template is a text file with `{CANDIDATE}` where the word goes. The script starts one session per candidate in safe mode, from an empty folder, on the cheapest model, in parallel, and prints every answer.

Safe mode is the point of the script. Subagents and ordinary sessions load the user's `CLAUDE.md`, so they answer from its definitions: asked about a term the file already defines, every candidate comes back with the same recited answer. A session in safe mode has only the word.

Put the template and the output in the session's scratch folder, not in a project.

### 6. Score it

Build one table: a row per candidate, a column per check, the wanted answer in the header, and each miss marked. Count the misses. Beside the table, quote the phrases from the open answers that show how each word was read. Those quotes usually explain the score better than the score does.

### 7. Read the result

| What came back | What it means |
| --- | --- |
| One candidate has the fewest misses and a clearly right open answer | Recommend it. |
| Two or more tie | The word test can't separate them. Decide on other costs: which is already in use, which has a second meaning that could collide, which is shortest. Or rerun the tied ones with `--runs 3`. |
| Every candidate passes | The word is not the problem. Look at the instructions around it: something is telling sessions to do the wrong thing. Say so. |
| Every candidate gets the same answer in nearly the same words | The run is spoiled. Either the sessions had the user's files loaded, or the question gave the answer away. Fix that and rerun; don't report it. |
| Even the best candidate misses a check | No word carries that meaning by itself. The thing needs one line of definition where it is used. |

### 8. Report it

Give the user the table, the telling quotes, your recommendation in one sentence, and the limits. The choice of word is theirs.

Always state the limits plainly:

- **One answer per candidate, from the cheapest model, is a signal.** It is not a measurement. Offer a rerun with `--runs 3` when the call is close or the name will be hard to change later.
- **It measures what a session says it would do,** which is its first reading. That is exactly what a name controls, but it is not a test of behaviour over a long task.

When the user picks a word, the old word has to be found and replaced everywhere it appears, and the new word is best recorded where the user's files define their terms.

## Beyond single words

The same method tests anything a session reads cold:

- **A category scheme.** Show the same rows under different words for "row" ("project", "topic", "area") and ask what each makes the session assume about every row: does it end, does it have milestones, is it a place to find things.
- **A whole rule.** Show the rule's text to a fresh session and ask what it would do in two or three concrete situations, including one the rule should not cover. Compare with what the user intended.
- **An index.** Show the index and ask where the session would look for three specific things. A wrong first guess is a row that needs rewording.

For these there are often no candidates to compare; the comparison is between the session's reading and the user's intent. Run two or three sessions (`--runs 3` with one "candidate") to see whether the reading is stable.

## Why each step is there

These came from real runs, described with their questions and results in `references/worked-examples.md`. Read it when a result is confusing or when you want a question to adapt.
