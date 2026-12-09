# The Claude Code side

Checked against the Claude Code docs (code.claude.com: terminal-config, settings, keybindings, interactive-mode) at version 2.1.x. Where the docs were silent, it says so; check again if behaviour differs.

## Who paints what

- **Terminal's profile** sets the background, plain text, bold text (all of Claude Code's headings and bold lead-ins), the cursor, the selection, and the 16 ANSI colours the shell and most tools use.
- **Claude Code's theme** paints its own colours on top: code and paths (a lavender in the default dark theme), the spinner and accents, diff backgrounds, dim hints, mode colours. These ignore the Terminal palette unless the theme is an ANSI one.

So a Terminal palette alone never fully matches; finish with a theme.

## Themes

`/theme` previews each theme live on a sample diff (Esc leaves without changing). Options: Auto (follows the terminal's light or dark background), Dark, Light, the colour-blind-friendly versions, Dark and Light "ANSI colors only" (`dark-ansi`, `light-ansi`: Claude Code uses the terminal's palette), and custom themes. The choice is saved as `"theme"` in `~/.claude/settings.json`; a value left in `~/.claude.json` by an older version applies only when no settings file sets one. The docs don't say whether `dark-ansi` also covers diffs and syntax highlighting, so check those in the preview.

## Custom themes

One JSON file per theme in `~/.claude/themes/`; the file name without `.json` is the slug, and choosing it stores `"theme": "custom:<slug>"`. Files reload live, but if the folder didn't exist when a session started, that session won't list the theme until it restarts: tell the user to try it in a new session.

```json
{
  "name": "Tidepool",
  "base": "dark",
  "overrides": {
    "claude": "#E8B86A", "text": "#DDE5DF", "inverseText": "#132630",
    "inactive": "#8AA3AB", "subtle": "#5E7984",
    "suggestion": "#9DBDF0", "permission": "#9DBDF0", "remember": "#B99BDB",
    "success": "#98C98A", "error": "#E27D7D", "warning": "#E3BC72", "merged": "#B99BDB",
    "promptBorder": "#6F8B95", "planMode": "#79C2BB", "autoAccept": "#B99BDB", "bashBorder": "#EBA7A0",
    "diffAdded": "#224B36", "diffRemoved": "#5A2A33",
    "diffAddedDimmed": "#1B3A31", "diffRemovedDimmed": "#3F2630",
    "diffAddedWord": "#2F7050", "diffRemovedWord": "#8A3A47",
    "userMessageBackground": "#1C3340"
  }
}
```

- `base` is any built-in theme; tokens not listed fall through to it. Unknown tokens and bad values are ignored.
- Values: `#rrggbb`, `#rgb`, `rgb(r,g,b)`, `ansi256(n)` or `ansi:<name>` such as `ansi:cyanBright`.
- Token groups: text and accent (`claude`, `text`, `inverseText`, `inactive`, `subtle`, `suggestion`, `permission`, `remember`); status (`success`, `error`, `warning`, `merged`); input and modes (`promptBorder`, `planMode`, `autoAccept`, `bashBorder`, `ide`, `fastMode`); diffs (`diffAdded`, `diffRemoved`, their `Dimmed` and `Word` forms); backgrounds (`userMessageBackground`, `bashMessageBackgroundColor`, `memoryBackgroundColor`); fullscreen only (`userMessageBackgroundHover`, `selectionBg`, `composerSidebarBackground`).
- Pick the code colour (`permission`) so it differs from the bold colour; otherwise headings and code look alike. Check every text token against the background (4.5:1 or more) and plain text against each diff background.

## Notifications

`"preferredNotifChannel"` in `~/.claude/settings.json`: `auto` (default), `terminal_bell`, `iterm2`, `iterm2_with_bell`, `kitty`, `ghostty`, `notifications_disabled`. In Terminal.app, `auto` rings the bell only when Terminal's audible bell is off, so it is easy to end up with no signal. Set `terminal_bell`, then choose in the profile how Terminal answers a bell: sound, flash, a badge on the Dock icon and window, a Dock bounce when in the background (spec `bell`). Test with `sleep 5; printf '\a'` in an idle window, then switch apps. For a sound regardless, the docs suggest a Notification hook running `afplay /System/Library/Sounds/Glass.aiff`.

Edit `settings.json` as JSON with its own indentation kept (load, change one key, dump with the same indent) and show the user the one-line diff.

## Window titles

Claude Code sets the window title to its session name (with a status mark such as ✳). Terminal adds the folder, the command and its arguments, and the window size around it. Spec `clean_title: true` leaves only the program's title, which makes the Window menu and ⌘` switching readable with several sessions open.

## Keys

- **Option as Meta** (spec `option_as_meta`) is needed for Option+Enter (new line), Option+P (model picker), Option+O (fast mode) and Option+B/F/D (word moves). The cost: Option no longer types special characters such as é, — or ™ in Terminal. Ask before turning it on. `/terminal-setup` turns it on only on macOS 26 and earlier, and also turns the audible bell off.
- **New lines** without Option: Ctrl+J and backslash-then-Enter work everywhere. The docs don't list Terminal.app for Shift+Enter, but it worked in testing; ask the user what they use.
- **Custom keybindings** live in `~/.claude/keybindings.json` (`/keybindings` opens it); the `keybindings-help` skill covers the format. With Option as Meta off, the Option-based defaults can move to Ctrl+X chords.
- **Fullscreen** (`/tui fullscreen`, back with `/tui default`) keeps the input box in view and takes mouse scrolling; hold Fn while dragging to select text in Terminal.
