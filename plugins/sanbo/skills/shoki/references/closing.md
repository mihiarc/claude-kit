# A project's closing

A project ends when its outcome is reached, when the user drops it, or when the user answers
"closed" for one past its end. An area never ends; a project inside one ends on its own
`Outcome (<project>):` line. Each project that ends leaves one entry in the work log, so the
finished project can be accounted for later, by goal, after its task records are gone. It is an
entry like any other, drafted by shoki and confirmed by the user in the weekly review, so the
user's role and the result are their word.

## Who starts it

Shoki itself, when a project's last task closes and the evidence shows its outcome met
(`results.md`, The last task of a project). Otherwise sanbo, when the user says a project is
closed or dropped (sanbo asks "closed, or a new end?" for one past its end, or when shoki reports
a last task whose outcome isn't clearly met); sanbo sends shoki the topic and the project's name.

## Drafting the entry

1. **Read what is left of it**: the board's `Serves:` and `Outcome:` lines for the topic; the
   progress list's lines for the topic (`grep` by topic), its `Result` lines above all; the log's
   entries that served it; the records of its tasks still present (`projects.py record
   <folder>`).
2. **Check the evidence live**: the acceptance, reply, release or merged PR that shows the result.
3. **Write one draft entry** in the week the project closed, through `worklog.py merge -` with
   the week's heading and the entry on stdin (a heredoc), so no scratch file is written. Its
   first evidence link identifies it, so it must be one the log doesn't hold yet (`grep -F` the
   log for it): when the evidence's own link is already there (the sweep logged the same thread),
   lead with another (the acceptance message itself, the release, the merged PR). `merge` must
   print `added 1`, or `already in the log` when a retry finds this same entry in; it exits 1 when
   another entry holds the link, and the closing isn't drafted until it is in:

   ```
   - [draft] [internal] **Closed: <project>. <what it achieved, in a few words>.** Role: <led|co-led|contributed|supported>. Serves: <the goals it served>. Outcome: <the result, and for whom; for a dropped project, that it stopped, when and why>; outputs: <each output and where it lives>. Evidence: <the source that shows the result>; <a second link>
   ```

   The role is the user's part in the whole project, told apart from what sessions and other people
   did. Mark it `public` only when everything it names is already public.
4. **Once it is in, tell sanbo** in one line that the closing entry is drafted, so it takes the `Outcome:` line
   and, when nothing else in it is open, the topic's section off the board (its lines), asking the
   user about each open line first; fukukan removes its own. The entry is confirmed in the next
   weekly review, with the rest of that week.
