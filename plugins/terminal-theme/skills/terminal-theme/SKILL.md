---
name: terminal-theme
description: Customize how macOS Terminal.app looks and behaves for Claude Code by comparing options side by side. Opens rounds of up to six live Terminal windows, one setting changing per round (colour palette, font, letter height and size, weight, line spacing, cursor, translucency), then applies the user's pick to their profile and open sessions. Also matches Claude Code itself to the terminal (a custom /theme, bell notifications, clean window titles, Option-key trade-offs). Use whenever someone wants to change, fix or try out their Mac terminal's theme, colours, font, font size, spacing, cursor or transparency; says headings or text in Claude Code look wrong (all red, too faint, too tall, hard to read); wants Claude Code's colours to match the terminal; or asks to try fonts or palettes. Not for iTerm2, Ghostty or other terminals, the Claude Code status line (statusline-setup) or key remapping alone (keybindings-help).
metadata:
  version: "1.0.0"
---

# Terminal theme

Tune macOS Terminal.app for reading Claude Code: find what causes what the user sees, then let them choose by eye, one setting at a time, in live windows side by side. People can't say in advance which font or shade they want, but they can always say which of six they prefer, and "something between these two" is a perfectly good answer to build the next round from.

Everything runs through `scripts/tt.py` (paths here are relative to this skill's folder; run it with `python3`). It builds `.terminal` profile files, opens comparison windows, applies a winner and cleans up. Read `references/profile.md` before writing a spec; it also lists the Terminal quirks the script already works around.

## Ground rules

- **Never type into a busy tab.** Windows running Claude Code (or anything else) are busy. Text sent there lands in that program; in Claude Code it becomes unsent paste in someone's input box. `tt.py` only runs samples in idle new windows it found by id. Don't hand-roll AppleScript that uses `front window` or `do script` without the same checks.
- **Leave the user's original profile alone.** Build new profiles from a copy, under a new name, so going back is always one click. `promote` refuses to replace an existing profile unless given `--replace`; use that flag only for a profile this session made.
- **Clean up every round.** Close the comparison windows and delete their profiles once the user picks, so their profile list stays short.
- **Say what you couldn't verify.** Screenshots usually fail (no Screen Recording permission). Check results with `tt.py windows`, and tell the user what they need to look at themselves.
- **Ask before trade-offs.** Option as Meta costs special characters; translucency costs contrast; installing fonts changes the system. Offer, explain, then act on their word.

## 1. Read what's there

```bash
python3 scripts/tt.py windows                       # open windows: id, profile, fonts, grid, busy, title
python3 scripts/tt.py export -o base.terminal       # the default profile, to build from
python3 scripts/tt.py contrast base.terminal        # its colours against its background
```

Also read `"theme"` in `~/.claude/settings.json`. Then explain the cause of what the user sees in one or two plain sentences before proposing anything, for example: "every bold word and heading is red because your profile's bold-text colour is the same red as its error colour." Work in a scratch folder; keep the session's `.terminal` files and specs there.

## 2. Agree a direction

Ask what they want with a few concrete options (tune what they have, a calmer dark theme, a branded palette, a light theme) and, separately, whether to try fonts. `assets/palettes.json` has tested dark palettes to start from. Mixed answers are useful: "between 1 and 2" means interpolate, not pick.

## 3. Run comparison rounds

Each round changes one thing, so the user can see what each change does. A sequence that worked well:

1. **Palette:** six palettes in the current font.
2. **Font:** 6 fonts in the chosen palette (`references/fonts.md`; install candidates with Homebrew casks). Keep the top two picks, then offer a second, more distinctive round.
3. **Palette refinement:** 5 variations around the favourite plus the favourite itself, each moving along one axis: hue, darkness, heading colour.
4. **Text:** weight (Regular, Medium, SemiBold), size, line spacing.
5. **Cursor:** block, bar or underline, steady or blinking. Only the active window shows the real cursor, so tell the user to click into each one.
6. **Translucency:** opaque, then 95 % to 75 % with and without blur.
7. **Letter height**, when text "feels too tall": size steps of ¼ pt with the `prose` sample (see below).

The user can skip, reorder or revisit any of these. When they ask "what else can I compare?", offer the menu: Claude Code's colours, size and weight, line and letter spacing, cursor, translucency, default window size, title, notifications, keys.

For each round, write a variants file (format in `references/profile.md`) with its own prefix, such as `Font · ` or `Cursor · `, then:

```bash
python3 scripts/tt.py variants base.terminal round.json -d round-N     # builds profiles + manifest.json
python3 scripts/tt.py contrast round-N/<one>.terminal                  # check colours you invented
python3 scripts/tt.py grid round-N/manifest.json --sample claude       # or --sample prose
```

- Put the current choice in slot 1, labelled "(now)", so every round has a baseline.
- Use the `claude` sample for colours, fonts and cursor (mock Claude screen: headings, code, diff, dim text, italics, look-alike glyphs, all 16 colours). Use `prose` for size, weight and spacing; reading comfort shows only in paragraphs.
- After the grid opens, describe each window in a short plain bullet (what it is, what is different), say what to look at, and name the one you would start with. Check the grid sizes in the output: when columns differ between options, say so, because it changes how much fits on a line.
- If the user's sessions are on another display, mention dragging a window there, or rerun with `--screen N`.

When they pick:

```bash
python3 scripts/tt.py cleanup --prefix "<round prefix>" --windows round-N/windows.json
```

Carry the pick forward as the next round's base (build it into `base.terminal`, or keep the chosen variant's file).

## 4. Apply the choice

Name the profile after the user's pick (a palette name such as "Tidepool" reads better than "Custom"). Then:

```bash
python3 scripts/tt.py build base.terminal final.json -o Tidepool.terminal   # final.json sets "name": "Tidepool"
python3 scripts/tt.py promote Tidepool.terminal --default
```

`promote` imports the file under the name inside it, makes it the default and startup profile with `--default`, and switches every open tab that uses it, routing through another profile so the new font takes. Applying a profile to a window running Claude Code only changes how it looks; nothing is typed. Confirm with `tt.py windows` that the sessions show the new profile and font.

Each later tweak (size, spacing, cursor, alpha) builds from `Tidepool.terminal`, keeps the name, and adds `--replace`: `promote Tidepool.terminal --replace`. If a tab can't be switched, `promote` keeps the old version and says so, rather than deleting a profile a session still uses. If the import fails, it puts the old name back.

If the user tried a comparison profile on a live window via ⌘I, `cleanup` keeps that profile and says so; switch the window to the final profile first.

## 5. The Claude Code side

Read `references/claude-code.md`. Usually offer, in this order:

1. **Theme:** `/theme` to preview the built-ins (Dark mode "ANSI colors only" uses the terminal palette), then, if none fits, write a custom theme in `~/.claude/themes/<slug>.json` that matches the profile. Give code a colour distinct from the headings.
2. **Notifications:** `preferredNotifChannel: terminal_bell` in `~/.claude/settings.json`, and a profile bell that badges and bounces rather than beeps (spec `bell`). Worth it when several sessions run at once.
3. **Window titles:** spec `clean_title: true`, so each window reads as its Claude session name.
4. **Keys:** explain the Option as Meta trade-off; leave it off unless asked. Hand key remapping to `keybindings-help`.

## 6. Wrap up

Summarise the final setup in a few labelled lines (font and size, spacing, colours, cursor, titles, notifications), list what was kept as alternatives (the original profile, a runner-up), and uninstall fonts that were installed only for comparison and not chosen, saying which. The profile lives in Terminal's own settings; for another Mac, `tt.py export <name> -o '<name>.terminal'` makes a file that imports with a double-click (Terminal names the profile after the file).

If anything cost time along the way, log it where the user keeps such notes, if their CLAUDE.md names a place.
