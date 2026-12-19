# A safe copy

The copy keeps what makes real data worth using (amounts, dates of sessions, statuses, gaps, how
many of everything) and none of what belongs to a person. This is the method. The script is yours
to write for the app in front of you.

**Why it is this strict.** On one app, a script that cleaned a copy covered contact details: emails
and phones. Children's birth dates, health answers, guardians, signatures and the text of sent
emails were all still real. A later, wider pass still missed which school each child went to,
because the column held a code and not a name. Nobody had decided to leave them. Nobody had been
made to decide.

## 1. Copy

- Ask which source may be copied, if the user's rules don't say. Prefer a local or test database
  to the live one. Only ever read from the source.
- Put the copy in a database with its own name, on the user's machine.
- The script that changes it checks the database's name first and refuses any other.
- Scripts print counts and column names, never values. What a script prints ends up in a transcript.
- Leave uploaded files and photos out.

## 2. List every column

Read the columns from the database itself (`information_schema.columns` in Postgres and MySQL),
not from memory or the app's code. Every column of every table goes on one list, whatever its type:
text, json, arrays, dates, numbers, yes or no, files, and links to other rows. Each is marked:

- **safe**, with the reason it says nothing about a person (a status, a price, a product's name), or
- **private**, with what replaces it.

**A column that isn't on the list stops the run before anything is changed.** Then a column added
next month is met by a decision. A list of only the private columns does the opposite: whatever
was forgotten stays real, and nothing says so. PostgreSQL Anonymizer offers the same choice as
"[privacy by default](https://postgresql-anonymizer.readthedocs.io/en/stable/privacy_by_default/)":
every column masked unless a rule unmasks it.

Don't rely on a tool that guesses private columns from their names. The same project says of its
own [detection](https://postgresql-anonymizer.readthedocs.io/en/stable/detection/) that you "still
need to review the entire database model in search of hidden identifiers".

Go through these one at a time. They are the ones that get missed:

| Kind | Where it hides |
| --- | --- |
| Birth dates, and ages, school years or graduation years | Date and number columns |
| Health, allergies, needs, consent | Yes or no columns beside the text, which say something on their own |
| Other people | Guardians, emergency contacts, referrers, whoever wrote a note |
| Signatures, typed or drawn | Agreements, waivers |
| Messages already sent | Bodies, subjects, delivery errors |
| Where someone goes or lives | A code or a link to a short list: school, club, employer, branch. The list of schools is safe; which child has which is not |
| What someone wrote | Notes, reasons, "other", search terms |
| Copies of rows | Audit logs, webhook payloads, form data kept as json |
| A name inside something public | A title, a slug, a team or file named after a person |
| Traces | IP addresses, devices, sign-in tokens, sessions, ids at a payment or email service |

NIST's guide to de-identifying data makes the same points: dates of birth have high potential to
re-identify someone, free text needs knowledge of the field to clean, and a fact that isn't a name
can still identify a person when it is combined with others ([SP
800-188](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf), section 4.2).

## 3. Replace

Replace so that the app still makes sense, or the jobs will teach you about your script:

- **One invented person per real person, everywhere they appear.** Families that share a last name
  still do. No invented name is also a real one in the source.
- **Emails at `example.test`, phones from the numbers set aside for fiction** (in North America,
  555-0100 to 555-0199).
- **Text of about the same length.** Empty stays empty: gaps are part of what you came to see.
- **Birth dates move**, by enough to be wrong and not so far that an age or an age group changes.
- **Health answers and other yes or no facts** go to as many people as before, but not the same ones.
- **Codes and links that say something about a person** are dealt out again among them.
- **Signatures, message bodies, payloads, tokens and sessions** are emptied, or their rows removed.
- **Amounts, statuses and the dates of bookings stay**, if the user agrees: they are why you are
  using real data.

Give the person you are playing a sign-in of their own at `example.test`.

## 4. Check, before the app is opened

Use a second script that doesn't read the list, so a mistake there can't hide itself. Better, have
a fresh subagent write it from this section and the two databases' names. It prints counts per
column and does four things:

1. **Looks for real values.** Take every full name, last name, email, phone and street address from
   the source, and look for each in every text, json and array column of the copy.
2. **Compares row by row.** A search can't find a birth date, a yes or no, or a code, because those
   values are ordinary. So for each row in both databases, count how many values are unchanged, in
   every column of every type. Read the whole result: each column that is mostly unchanged has to
   be one you can defend as safe. A column dealt out again will match by chance on some rows.
3. **Looks for shapes**: any address not at `example.test`, any phone outside the invented range.
4. **Proves it can fail.** Put one real name in the copy, see the check catch it, then take it out
   and run it again.

It passes when the search finds nothing, or when each thing left is explained as an ordinary word
or a place. If it can't be made to pass, don't open the app on the copy: use made-up data, and
tell the user why.

## 5. Run the app on it

- Point every database setting at the copy, the direct or "unpooled" one too.
- Blank the keys for email, texts, payments, calendars, file storage, analytics and error reports,
  so that a job you do can't reach a real person. Check for a settings file the app loads by itself.
- If sign-in sends a code or a link, have it written to a local file or the log.
- Use a port nobody else is using, and check the page's title before you trust what you see.
- Save the starting state (a dump, or a second copy to restore from), and write down the command
  that resets it.

## 6. Afterward

The copy is still made from real people's records, and a rare combination of facts can point at
someone even with the name gone. Keep it on the machine, share screenshots only privately, and
delete the copy when the comparison is done. Never publish a screenshot from a copy that didn't
pass.

## With made-up data

Where no real copy exists or is allowed, use the app's own sample data if it has any, and add to it
until each job has something to do. Make some of it awkward on purpose: a long name, a family of
four, a missing phone, a half-paid bill, a full class, more rows than fit on a screen. Tidy data
hides most of what this routine looks for. Use no real person's details, your user's included.
