# The start check

Sanbo opens with what is urgent and important, from the board. A board line says what was true
when it was written, so an opening once told the user a reply would decide a paper's scope when
the reply had come in hours before. The start check reads again the threads those lines name, and
only those, so the opening's urgent lines are current. It is hisho's job, run by a helper sanbo
starts beside its catch-up (sanbo's SKILL.md, Starting a session, step 2).

## When it runs

At each sanbo start. Sanbo runs `python3 -I "<sanbo skill folder>/scripts/projects.py" urgent`
first: it prints each urgent and important line whole, with its line number, and the mail and
Slack threads it names. When it names no thread, there is nothing to check and no helper starts.

## Starting the helper

Sanbo starts it with the Agent tool, a general-purpose subagent on the cheapest model, in the same
message as the catch-up helper when one runs, and waits for both. Its prompt, with the paths
filled in, since `${CLAUDE_SKILL_DIR}` means nothing to the helper:

```text
You are hisho's start-check helper. Follow "The run" in <hisho skill folder>/references/start-check.md;
read it first. Here is what `projects.py urgent` printed:
<its output>
Write nothing, send nothing, draft nothing, read no other thread. Return your answer as your whole reply.
```

## The run

1. **For each line that names a thread**, read the thread: Slack through the Slack connector by
   its channel and the message's time; Gmail through the mail connector. A `Gmail <id>` may name
   a message or a thread, and boards hold both: read it as a message first (`get_message`), which
   gives its thread id, then read that thread whole. Only when it isn't a message, read it as a
   thread id. Find the newest message the line already accounts for: the one it quotes or cites
   by date. With none, take the last 7 days.
2. **List each message newer than that**, from anyone, the user's own included: who, when, and
   the one sentence that bears on the line, quoted.
3. **Change nothing.** The run reports; it writes no board or progress line and stamps no
   `Checked hisho`, since it reads only some threads. An `Owed to` line the user has since
   answered is reported as answered, with the quote, and hisho's next check removes it and logs
   it as `Sent` (`references/check.md`, Fix the board).
4. **A line that names no thread** is listed as "no thread named", unread. A thread the connector
   can't open is "not read", with the reason, never a guess.

## The answer

At most 10 lines, one per urgent line, in `urgent`'s order:

```text
START-CHECK
- L60 · Example paper: Dana replied Fri 08:20: "Take the extra week if you need it." (Gmail <id>)
- L94 · Example service: nothing since Dec 16 (Slack C0EXAMPLE1)
- L50 · Example admin: no thread named
```

Sanbo folds each new
reply into the opening's line for it ("Dana replied this morning, offering more time: send today
or take it?"), and says nothing of lines where nothing moved.
