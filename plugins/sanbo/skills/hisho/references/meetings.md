# Meetings

Meeting notes hold asks, promises, decisions and dates that touch the user's work, often with no
mail to follow. Hisho reads them only when the user's CLAUDE.md names where they are (a folder of
notes docs, say), and reads the ones modified since its last check, or in the last 7 days with
none. Notes are private: what hisho reads from them stays on this machine.

## Finding the candidates

A subagent on the cheapest model reads each notes doc and returns, per meeting: its title and
date, whether the user attended (the notes' attendee list and the transcript's speakers; the
calendar shows only their reply to the invitation), and the candidates, each with its quote:

- **next steps** that name the user;
- **decisions** that touch one of the user's topics;
- **dates and promises** made to or by the user.

To find the docs, search by title or folder and filter the results by modified time yourself: a
file search that joins a title clause to a date clause can come back empty with no error. A folder
of shortcuts gives each shortcut's own time, not its notes doc's, so read the time from the target.

Generated notes summarize, and a summary can put words in someone's mouth. So each candidate is
then checked against the transcript, where there is one.

## Confirming with the transcript

Some notes docs carry the meeting's transcript (in a tab of its own when the organizer turned it
on). For each candidate, find the moment in the transcript and quote it: search the transcript for
the candidate's own key words (its verb and its object, such as "send" and "materials"), read the
whole turn around each hit, and quote the sentence that carries it.

- **Confirmed**: the transcript shows it, in the speaker's own words. It goes on as the meeting's
  source. The speaker is the name heading the turn the quote sits in, which in a long turn is
  far above the quote: find that heading, and never infer the speaker from the topic. A turn with
  no name heading leaves the speaker unclear (Who is the user).
- **Notes only**: no transcript, or the transcript doesn't show it. It is asked, never written:
  the chores list the notes-only items as one batch ("did you agree to these?"), each with its
  quote from the notes.

The user's own lines in the transcript are scanned too, for promises the notes left out ("I'll
send", "I can run that tomorrow", "let me check"). Each is a candidate, confirmed by the line
itself.

## Who is the user

The user's full name or surname is them. A bare first name counts only when the context settles
it (who was speaking to whom, the topic, the meeting's attendees), since a colleague may share it.
Otherwise the item is marked unclear and asked, never assigned.

## What goes on the board

Each candidate is checked against the board as a mail ask is, and goes on only from the doc
itself:

- **A promise the user made, or an ask they agreed to**, becomes an `Owed to <person>` line (a
  reply, a call, a comment) or a `Due` line (a date), citing the meeting and its date. Work for a
  session goes to fukukan in one message instead.
- **An ask the user didn't agree to** is a request, never a board line until they take it. It
  comes in the chores as "take or decline?", with its quote. An ask made in a meeting the user
  missed is always one of these.
- **A date or promise made to the user** becomes a `Waiting on <person>` line with a check date.
- **Code work** goes to fukukan in one message, with its quote: fukukan checks it against the
  open issues in the topic's repos, searched by the repo's own terms, and an issue that covers it
  means nothing more. It never becomes a board line.
- **A meeting the progress list already records** adds only what that line lacks.
- **A decision that contradicts the user's record** (a decision in force, a `Decided:` line, a
  state file) goes to sanbo in one message, with both sources.

## A meeting the user missed

When a meeting the user was invited to and didn't attend touches one of their topics, the chores
carry a short debrief: three to five lines on what was decided and what was asked of the user,
each with its quote, and any conflict with their record flagged. Meetings that touch none of their
topics get no debrief.
