# A safe copy

The copy keeps what makes real data worth using (amounts, dates of bookings, statuses, gaps, how
many of everything) and none of what belongs to a person. This is the method. The script is yours
to write for the app in front of you. With made-up data, go to section 5.

**Why it is this strict.** It is easy to clean contact details and think the job is done. That leaves
birth dates, health answers, guardians, signatures and the text of sent messages real, and facts
stored as a code, such as which school a child goes to, are missed even by a careful second look.
Nobody is made to decide.

## 1. Copy

- Copy only a source the user has said yes to. Prefer a local or test database to the live one.
- Connect to the source read-only (in Postgres, a role that can only read, or
  `default_transaction_read_only`), in every script that touches it.
- Put the copy in a database with its own name, on the user's machine.
- Every script that writes checks the name of the database it is connected to, and refuses any other.
- Scripts print counts and column names, never values. What they print ends up in a transcript.
- Leave uploaded files and photos out.

## 2. List every column

Read the columns from the database itself (`information_schema.columns` in Postgres and MySQL),
not from memory or the app's code. Every column of every table goes on one list, whatever its type:
text, json, arrays, dates, numbers, yes or no, files, and links to other rows. Each is marked:

- **safe**, with the reason it says nothing about a person (a status, a price, a product's name), or
- **private**, with what replaces it.

**A column that isn't on the list stops the run before anything is changed**, so a column added next
month is met by a decision. A list of only the private columns does the opposite: whatever was
forgotten stays real, and nothing says so. PostgreSQL Anonymizer calls this "[privacy by
default](https://postgresql-anonymizer.readthedocs.io/en/stable/privacy_by_default/)". Don't rely on
a tool that guesses private columns from their names: the same project says you "still need to review
the entire database model" ([detection](https://postgresql-anonymizer.readthedocs.io/en/stable/detection/)).

These are the ones that get missed:

| Kind | Where it hides |
| --- | --- |
| Birth dates, and ages, school years or graduation years | Date and number columns |
| Health, allergies, needs, consent | Yes or no columns beside the text, which say something on their own |
| Other people | Guardians, emergency contacts, referrers, whoever wrote a note |
| Signatures, typed or drawn | Agreements, waivers |
| Photos and files | Links to profile pictures, scans and uploads. The link still opens the real photo, even with the files left out |
| Messages already sent | Bodies, subjects, delivery errors |
| Where someone goes or lives | A code or a link to a short list: school, club, employer, branch. The list of schools is safe; which child has which is not |
| What someone wrote | Notes, reasons, "other", search terms |
| Copies of rows | Audit logs, webhook payloads, form data kept as json |
| A name inside something public | A title, a slug, a team or file named after a person |
| Traces | IP addresses, devices, sign-in tokens, sessions, ids at a payment or email service |

NIST's guide says the same of birth dates, free text, and facts that identify someone only in
combination ([SP 800-188](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf),
section 4.2).

## 3. Replace

Replace so that the app still makes sense, or the jobs will teach you about your script:

- **One invented person per real person, everywhere they appear.** Families that share a last name
  still do. No invented name is also a real one in the source.
- **Emails at `example.test`, phones from the numbers set aside for fiction** (in North America,
  555-0100 to 555-0199).
- **Text of about the same length.** Empty stays empty: gaps are part of what you came to see.
- **Birth dates move**, by enough to be wrong and not so far that an age or an age group changes.
- **Yes or no facts, codes and links about a person** are dealt out again: as many of each as
  before, on different people.
- **Signatures, message bodies, payloads, tokens and sessions** are emptied, or their rows removed.
- **Links to photos and files** are emptied, or point at a placeholder in your own folder.
- **Amounts, statuses and the dates of bookings stay**, if the user agrees.

Give the person in the jobs a sign-in of their own at `example.test`.

## 4. Check, before the app is opened

Use a second script that doesn't read the list, so a mistake there can't hide itself. Better, have
a fresh subagent write it from this section and the two databases' names. It prints counts per
column. **All four parts have to pass:**

1. **No real value is found.** Take every full name, last name, email, phone and street address from
   the source, and look for each in every text, json and array column of the copy. Passes at 0, or
   when the script shows that each thing left is an ordinary word or a place (it is in a dictionary or
   place list, and that row's value differs from the source's). Anything else is replaced.
2. **No private column is unchanged, row by row.** A search can't find a birth date, a yes or no, or a
   code, because those values are ordinary. So for every column of every type, match each row to its
   source row and count how many still hold the same value. **Count only the rows where the source
   holds something**: filled in, or "yes". A column that is mostly "no" looks unchanged even when
   every "yes" has moved. Then hold the counts against the list:
   - Replaced, moved or emptied: 0 unchanged.
   - Dealt out again: about what chance gives. If 5 in 100 had a "yes", about 5 in 100 of those still
     do. If nearly everyone shares one value, chance can't be told from a miss, so empty it instead.
   - Unchanged everywhere: it is on the list as safe, with a reason you can defend.
3. **No wrong shapes.** No address outside `example.test`, no phone outside the invented range, no link
   to a photo or file that isn't your placeholder.
4. **It can fail.** Put one real name and one real birth date back in the copy, see parts 1 and 2
   catch them, restore, and run it all again.

If any part can't be made to pass, don't open the app on the copy. Delete it (section 7), use made-up
data, and tell the user why.

## 5. Run the app on it

- **Put the settings in the command that starts the app**, from a script in your own folder, and not in
  the repo's settings files. If starting or building the app writes into its repo, run it from a clone
  in your folder.
- Point every database setting at the copy, the direct or "unpooled" one too. Look for a settings
  file the app loads by itself.
- Blank the keys for email, texts, payments, calendars, file storage, analytics and error reports.
- If sign-in sends a code or a link, have it written to a local file or the log.
- Use a port nobody else is using.
- Save the starting state, and write down the command that resets it. That script checks the
  database's name too.

Then run the safety gate in SKILL.md. Ways to confirm each part:

- **Which database, in Postgres:** start the app with a label of its own (`PGAPPNAME=<label>`, which
  Node's `pg` and libpq read). Request one page that uses the database, throwing the output away, and
  read `datname` for that `application_name` in `pg_stat_activity`. Nothing there means it is
  connected somewhere else. Don't match on port numbers: they differ when Postgres runs in Docker.
- **An app somebody else started** has no label of yours. Start your own from your script, on its own
  port, and use that one.
- **No other database:** `lsof -nP -i -a -p <pid>` lists every server the app's process is connected to.
  For a database kept in a file, `lsof -p <pid>` names the open file.
- **What is switched on:** list the names of the settings that have a value, never the values, in the
  running process (`ps eww -p <pid>`, piped so that only names print) and in each settings file it loads.

## 6. Made-up data

Give it a database of its own too, made from the app's migrations and sample data, never the one
someone is developing on. Add to it until each job has something to do, and make some of it awkward
on purpose: a long name, two people with the same name, a missing phone, a half-paid bill, a full
class, more rows than fit on a screen. Tidy data hides most of what this routine looks for. Use no
real person's details, your user's included.

## 7. Delete it

A copy of real data is still made from real people's records, and a rare combination of facts can
point at someone even with the name gone. Keep it on the machine, and share screenshots only
privately. Delete the copy, its dumps, the saved start and any second copy:

- when the check fails and you give up on it
- when the run is abandoned, or no build is coming
- after the comparison

Check the name before dropping a database. Then look for what is left, and tell the user what was
deleted, or where the copy still is and what it is waiting for. Screenshots go when the user is done
with them.
