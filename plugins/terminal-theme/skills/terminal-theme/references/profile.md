# Terminal.app profiles: keys, specs and quirks

## The spec `tt.py build` and `tt.py variants` read

A spec is JSON. Every key is optional; anything not named keeps the base profile's value.

```json
{
  "name": "Tidepool",
  "colors": {"background": "#132630", "text": "#DDE5DF", "bold": "#8ED6C4", "cursor": "#8ED6C4",
             "selection": "#24434F", "black": "#1C333E", "bright_black": "#6F8B95", "red": "#E27D7D"},
  "background_alpha": 1.0, "blur": 0.0,
  "font": "VictorMono-Regular", "size": 14.75,
  "letter_spacing": 1.0, "line_spacing": 1.1,
  "cursor": "bar", "cursor_blink": true,
  "bell": {"audible": false, "visual": false, "badge": true, "bounce": true},
  "clean_title": true,
  "option_as_meta": false,
  "columns": 100, "rows": 40,
  "raw": {"AnyTerminalKey": "value"}
}
```

- **colors:** `background`, `text`, `bold`, `cursor`, `selection`, the eight ANSI names (`black` … `white`) and their `bright_` versions, or any Terminal key ending in `Color`. Values are `#RRGGBB`, or `#RRGGBBAA` for alpha. A `note` key is ignored, so palettes from `assets/palettes.json` can be passed as they are.
- **font:** the PostScript name (`tt.py fonts victor` finds it), not the family name. Fractional sizes such as 14.75 work.
- **letter_spacing / line_spacing:** Terminal's character and line spacing, 1.0 = normal.
- **cursor:** `block`, `underline` or `bar`.
- **background_alpha + blur:** translucency. Alpha below 1 shows what is behind; blur 0–1 frosts it.
- **clean_title:** turns off everything Terminal adds to the title (folder, process, arguments, size, TTY, profile name), so the title is what the program sets. Claude Code sets its session name.

A variants file wraps several specs:

```json
{"prefix": "Size · ", "common": {"line_spacing": 1.1},
 "variants": [{"label": "15 pt (now)", "size": 15}, {"label": "14.5 pt", "size": 14.5}]}
```

Each profile is named prefix + label. The prefix is required and must be unique to the round (three characters or more, such as `Font · `), because `cleanup --prefix` deletes every profile that starts with it. `cleanup` also refuses a prefix that matches Terminal's own profiles.

## Underlying keys

| Spec | Terminal key | Notes |
|---|---|---|
| colours | `BackgroundColor`, `TextColor`, `TextBoldColor`, `CursorColor`, `SelectionColor`, `ANSI…Color`, `ANSIBright…Color` | Archived NSColor. `tt.py` writes sRGB, so hex values show as written. |
| font, size | `Font` | Archived NSFont `{NSName, NSSize}`. Built by hand, so fonts that only Terminal can load (SF Mono) still work. |
| letter_spacing | `FontWidthSpacing` | |
| line_spacing | `FontHeightSpacing` | |
| cursor | `CursorType` | 0 block, 1 underline, 2 bar |
| cursor_blink | `CursorBlink` | |
| blur | `BackgroundBlur` | |
| bell | `Bell`, `VisualBell`, `BellBadge`, `BellBounce` | `BellBounceCritical` bounces until clicked |
| clean_title | `Show…InTitle` (9 keys) | |
| option_as_meta | `useOptionAsMetaKey` | |
| columns, rows | `columnCount`, `rowCount` | size of new windows |
| bold_font, bright_bold | `UseBoldFonts`, `UseBrightBold` | |

## What AppleScript can and can't do

Terminal's AppleScript can set a profile's basic colours, font name and size, and can switch a tab's profile. It can't set ANSI colours, alpha, blur, cursor shape, spacing, bell or title options. So every change goes through a `.terminal` file: build it, then `promote` imports it under the same name and switches the open tabs to it.

## Quirks that cost time

- **Built-in profiles store colours differently.** Basic stores none (Terminal draws its defaults, which follow the Light or Dark appearance); Pro stores greys. `contrast` and translucency fall back to the appearance's black or white and mark it; ANSI colours a profile doesn't store are listed as Terminal's defaults without a ratio.
- **Bold colour drives Claude Code's headings.** Claude Code writes headings and bold lead-ins as plain bold, so Terminal's bold-text colour colours them all. A profile whose bold colour is red makes every heading look like an error.
- **No screenshots.** `screencapture` fails without Screen Recording permission. Verify through `tt.py windows` (profile, font, grid size) and say what couldn't be checked by eye.
- **`font size` from AppleScript is a whole number.** A 14.5 pt tab reports 14. `tt.py windows` also prints the size stored in the profile.
- **Cells are whole pixels.** On a 1× display Terminal rounds each character's width to whole pixels, so several nearby sizes (here 14–15 pt) fit the same columns and differ only in letter height, and a small letter-spacing step can jump to the next pixel (77 → 68 columns). Read the grid size in the output to see it.
- **Switching a tab straight to a re-imported profile can keep the old font.** `promote` switches through another profile (`--bounce`, default Basic, or any other if Basic is gone) and back.
- **Terminal names an imported profile after its file**, not after the name stored inside. `promote` copies the file to `<name>.terminal` first, and `variants` names files after their profiles.
- **Renamed profiles keep their old name on open tabs.** After renaming, tabs may still report the original name; `promote` treats both names as the old profile.
- **Comparison windows open where the screen is.** `grid` fills the display you name (`--screen`, 0 = the one with the menu bar). If the user's sessions live on another display with different scaling, suggest dragging one window there to judge.
- **AppleScript traps.** Variables are case-insensitive (`W` and `w` are one variable); `before` and similar words are reserved; iterating `every window` while closing windows skips some (iterate a list of ids); `repeat with i in (id of every window)` inside a `tell` fails (copy the list first); `front window` after `open` may still be an old window (find the new one by id). The bundled scripts already handle these.
- **`do script` into a busy tab types into whatever runs there.** Into a Claude Code session it lands as unsent paste. The scripts check `busy` and the profile name first; never bypass that.
