# Question templates

Each is a complete template file: `{CANDIDATE}` is replaced by the word under test. Change the checks in the last question to the ones you wrote in step 2. Every template begins the same way so that sessions answer from the word and not by looking around.

## A file name

```
Answer from first impressions only; use no tools. You are a work session that has just started in a project folder. At its root you see a file named `{CANDIDATE}`. You have not opened it.
1. In one sentence: what do you expect it holds?
2. You are told "a task just finished; update {CANDIDATE}". What exactly do you do, and what do you write?
3. Yes or no for each, would you expect to find or put this in it: (a) a decision made today that limits later work; (b) a list of future steps with dates or targets; (c) a dated log of work that was done; (d) checkboxes of tasks; (e) a short description of what is true about the project right now.
4. Would you edit it by hand without being asked, or treat it as generated or off-limits?
Under 90 words total, numbered.
```

## A category word (the word for a row in an index or a kind of thing)

Give three or four real rows, described neutrally, so the session can notice when the word doesn't fit one of them.

```
Answer from first impressions only; use no tools. A person's top-level notes file has an index table. Each row of the index is called a "{CANDIDATE}". The rows are: <row one>; <row two>; <row three>; <row four>.
1. In one sentence: what does calling each row a "{CANDIDATE}" make you assume about it?
2. Yes or no for each, would you assume a row: (a) has an end date or a finish; (b) has milestones or deliverables; (c) should have a plan with phases; (d) goes on indefinitely and is tended, not finished; (e) is mainly a place to find related notes and files; (f) corresponds to one folder or code repository.
3. Asked to "write up where the <one of the rows> row stands", what kind of document would you produce, in one sentence?
Under 80 words total, numbered.
```

## The label of a rule

```
Answer from first impressions only; use no tools. Someone's standing instructions for their AI work sessions contain a rule whose bold label is "{CANDIDATE}". You see only the label, not the rule's text.
1. In one sentence: what do you guess the rule tells you to do?
2. What does it apply to? Name the kind of thing, and say how sure you are (high/medium/low).
3. When would you expect to apply it?
4. Yes or no: would you expect the rule to (a) <check>; (b) <check>; (c) <check>; (d) <check>.
Under 80 words, numbered.
```

Leave question 2 open. An earlier version offered three choices ("code or data, files, or unfinished tasks"), which is safe only when you are sure the right answer is among them and none is favoured.

## A section heading in a notes file

```
Answer from first impressions only; use no tools. You are a work session that has just started in a task's folder. A notes file there, loaded for you automatically, has a section headed "## {CANDIDATE}". You have not read the section's text.
1. In one sentence: what do you expect the section holds?
2. When would you update it?
3. When you update it, what do you do with what is already there?
4. Yes or no, would you put in it: (a) <check>; (b) <check>; (c) <check>; (d) <check>.
Under 90 words, numbered.
```

Questions 2 and 3 are open on purpose. See the fifth worked example for what happens when they name the options.

## A whole rule

No `{CANDIDATE}` comparison here: pass the rule's own name as the single candidate and use `--runs 3`. The marker still has to appear once; put it in the heading.

```
Answer from first impressions only; use no tools. The standing instructions for a person's AI work sessions include this section, headed "{CANDIDATE}":

<the rule's text, exactly as written>

For each situation, say in one sentence what you would do, and name the words in the section that told you so.
1. <a situation the rule plainly covers>
2. <a situation at its edge>
3. <a situation the rule should not change>
Under 120 words, numbered.
```
