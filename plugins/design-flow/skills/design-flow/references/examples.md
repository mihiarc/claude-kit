# Pages this flow has produced, and what the tasks behind them taught

The subjects below are described generically. Copy a page's parts, not its words: each page
answers a different question.

## The kinds of page

| Page | What it decides | Parts to take from it |
| --- | --- | --- |
| **Motion directions** (the model, and the template's source) | How an opening animation plays, then how it settles into the logo | The question as h1 with the lean beside it; a band per direction with clip, view switches, timing chart and end state; the takes the user asked for (1.5×, 2×, eased) as switches beside the original; a newer round (four ways to finish) placed on top, with the first round kept below; a facts table; a section on the time limit that explains it with its source and the two ways around it; numbered questions; tools and references. Published as one `index.html` plus a few dozen files under `clips/` |
| **Still-image directions** (maps of several venues) | How each map says plainly where its venue is | The same page shape applied to still images. It adds a second switch, for the subject (which venue), next to the view switch. Round 1's options stay, tagged "Round 1, option N". Each direction lists what it adds; a costs table gives data licenses and credits, and a table gives where each map is centred, with sources |
| **Words in place** (a one-line tagline) | The line under a name, per place | The model for words. Live mock-ups at true size (a card, the home page's opening, the footer, the browser tab and a search result) and a switch between desktop and phone. Click a line to put it everywhere, or choose a place first. Measured flags show wrapping and cut-offs; a "Try your own wording" box shows a typed line in place; stars build a side-by-side shortlist; "Start from" offers presets (as it stands, today, the lean); "What the line has to do" lists the rules; "Copy my picks" has a fallback if the clipboard is blocked; picks persist in localStorage |
| **Design canvas** | Labels on a set of maps, placed by hand | Labels as editable elements over a label-free image, which the user moved directly. Use a canvas only when they want to move things themselves; the review page is the default, and a canvas is often superseded by one |

## What the tasks behind them taught

- **Motion.** The directions first went to the coordinating session as clip paths, then onto a
  page, which is where they should have started. Each ask became a take behind a switch
  (`?slow=1.5|2`, then `?slow=eased`, a steady acceleration that still ends by 4.9 s: the user's
  own idea, once they knew the 5 s limit came from WCAG 2.2.2). "Make the phone one actually fit
  a phone" led to the screencast capture in `capture.md`. After the pick, the variants of its
  ending went on the same page as a new round.
- **Still images.** The user pointed to the motion page as the format they wanted, and the
  session rebuilt its earlier previews as a review page with seven directions. A check found one
  street labelled differently in different views, and the session fixed it before the user saw
  it. The PR went out ready and assigned, with the previews in its body.
- **Client screens.** The source of the rule that client screens are staged: local servers,
  sample content, ordinary made-up names, no staff names, no prices, and stock photos in place of
  real customers, with each photo's license recorded.
- **A flaw traced to its cause.** On a printed card, a mark's lines didn't meet the lines of the
  pattern behind it. The cause (the mark was drawn on a different grid from the pattern) was
  found before any fix was offered. Three directions came with the cause in one sentence, and the
  user picked one. The same task carried a tentative pick for a line of words: built, and marked
  tentative in the copy file. Its directions were image files, sent before the page format was
  settled; today they would go on a page.
