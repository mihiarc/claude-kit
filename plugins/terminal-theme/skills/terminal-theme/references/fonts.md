# Fonts to compare

Free monospace fonts, by character, with their Homebrew cask and the PostScript name Terminal needs. Install with `brew install --cask <cask>`; after installing, `tt.py fonts <part of the name>` prints the PostScript names (an app that was already running may not see new fonts, but Terminal profiles store the name, so that doesn't matter).

## Clean and neutral

| Font | Cask | PostScript | Character |
|---|---|---|---|
| Menlo | built in | `Menlo-Regular` | Terminal's default; a useful baseline |
| SF Mono | inside Terminal.app | `SFMono-Regular` | Apple's; crisp and compact. Only Terminal can load it, which is why `tt.py` builds font data by hand |
| JetBrains Mono | `font-jetbrains-mono` | `JetBrainsMono-Regular` | tall lowercase, very legible at small sizes |
| IBM Plex Mono | `font-ibm-plex-mono` | `IBMPlexMono` | slightly typewriter, warm |
| Fira Code | `font-fira-code` | `FiraCode-Regular` | rounded, popular for code |
| Geist Mono | `font-geist-mono` | `GeistMono-Regular` | geometric, modern |

## With more character

| Font | Cask | PostScript | Character |
|---|---|---|---|
| Victor Mono | `font-victor-mono` | `VictorMono-Regular` (also Thin … Bold) | narrow and tall, looping cursive italics; narrow letters can read tall in paragraphs, so compare letter height with the prose sample |
| Maple Mono | `font-maple-mono` | `MapleMono-Regular` | rounded and friendly, cursive italics; variable font |
| Monaspace Xenon | `font-monaspace` | `MonaspaceXenon-Regular` | slab serif, typewriter feel |
| Monaspace Radon | `font-monaspace` | `MonaspaceRadon-Regular` | handwritten look, most of all in italics |
| Space Mono | `font-space-mono` | `SpaceMono-Regular` | geometric, retro-futuristic |
| Martian Mono | `font-martian-mono` | `MartianMono-StdRg` | wide and square, instrument-readout feel; fits fewer columns |

Not yet tried here: Iosevka (narrow, many styles), Recursive's "Rec Mono Casual", Commit Mono, Atkinson Hyperlegible Mono, Departure Mono (a pixel font: sharp only at sizes that are multiples of its 11 px grid).

## Weight and size

- Thin fonts read weaker on dark backgrounds; compare Regular against Medium.
- Italics show the most difference between fonts (Claude Code uses them for emphasis), and look-alike glyphs (`0O 1lI`) show weak weights first. The `claude` sample has both.
- Judge reading comfort with the `prose` sample: short lines hide how a paragraph feels.
- Fonts installed only for comparison and not chosen can be uninstalled at the end of the round (`brew uninstall --cask …`); say so when you do it.
