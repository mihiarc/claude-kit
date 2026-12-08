# Capturing the views, and checking the published page

Learned on a motion task, whose capture scripts lived in that session's scratch folder and are
gone. What follows is what they did.

## The phone view

- **Viewport:** the phone the user names. By default a large phone: 440 × 956 CSS px at device
  scale factor 3 (1320 × 2868 pixels). If the user names another, change the template's
  `.stage.tall` aspect ratio to match.
- **Stills:** Playwright or Chrome screenshots, with `viewport: {width: 440, height: 956}` and
  `deviceScaleFactor: 3`.
- **Clips:** don't use Playwright's video recorder for the phone. It records at CSS-pixel size and
  doesn't scale up, so a 3× page filled only the top-left quarter of its frame, and the rest was
  grey. Record with Chrome's screencast instead (CDP `Page.startScreencast` at the 3× size, with
  frames written to disk and joined with ffmpeg), then encode about 960 px wide.
- **The page frames it as a phone:** the template's `.stage.tall` sizes a phone clip at 440/956
  and fits it to the screen's height. Check that the clip fills that frame edge to edge.

## Desktop and dark

- Desktop at 1280 × 800 or wider, at 2× for stills. Dark is the same page with
  `colorScheme: 'dark'` (Playwright) or the site's own theme switch. It is not a CSS filter.
- Give each direction and view a file name the template can find:
  `clips/<option>-<view><take>.mp4` or `img/<option>-<view>.jpg`, where view is `desktop`,
  `desktop-dark` or `phone`.

## Motion: what to measure and show

- **Frame rate** on a phone profile with the CPU throttled 4× (CDP
  `Emulation.setCPUThrottlingRate`), headless Chromium against the local dev server. Measure the
  baseline (no motion, and today's version) too, so each number can be compared.
- **When it's done:** the time the last animation ends, measured on the page. Also measure the
  last visible change, by pixel-diffing the paused timeline, because the phone's crop can end
  earlier or later than desktop.
- **End state:** a still at the end, which is also what reduced motion shows. Check that reduced
  motion shows only that.
- **Takes:** each take the user asks for gets its own clips, in every view, with the take's suffix
  (`-slow1.5`, `-sloweased`) and its own row of times in the timeline.

## Checking the published page

After every publish, check it in two ways:

- **The published page, at desktop width:** open its URL in Chrome (the claude-in-chrome tools,
  in a new tab). Switch each view on at least one direction and screenshot. This shows that every
  file was published and loads. Claude in Chrome can't check phone width: `resize_window` reports
  success, but the viewport stays at desktop width.
- **The phone layout:** serve the same files you published over http (`python3 -m http.server`),
  so the relative `clips/` and `img/` load. Then screenshot them with Playwright at the phone's
  viewport and device scale. A global Playwright's bundled Chromium may be missing, so launch
  with `chromium.launch({channel: 'chrome'})`. Don't use headless Chrome's `--window-size` for
  this: it won't lay out narrower than 500 px.

Look at the screenshots: the phone clip fills its frame, every file loads, no text overflows, and
the dark view is really dark. Keep the screenshot with the task's other shots. Then run
`open <url>` so the page is on the user's screen.
