#!/usr/bin/env python3
"""Build, compare and apply macOS Terminal.app profiles.

Subcommands:
  windows                      list Terminal windows: id, profile, font, size, busy, title
  export NAME -o FILE          write an existing profile to a .terminal file
  build BASE SPEC -o FILE      apply a JSON spec of changes to a base .terminal file
  variants BASE VARIANTS -d DIR  build one profile per variant and a manifest.json
  contrast FILE                contrast of each colour against the background
  grid MANIFEST                open the variants side by side, each showing a sample
  promote FILE                 make a profile live: import, apply to open tabs, default
  cleanup --prefix P           close idle comparison windows and delete their profiles
  fonts QUERY                  PostScript names of installed font files matching QUERY

Colours are written as sRGB, so a hex value shows as that hex. The AppleScript parts
never type into a busy tab and never act on "front window": each new window is found
by comparing window ids before and after it opens.
"""
import argparse
import base64
import json
import math
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from plistlib import UID

HERE = Path(__file__).resolve().parent
SAMPLES = {"claude": HERE / "samples/claude.sh", "prose": HERE / "samples/prose.sh"}

COLOR_KEYS = {
    "background": "BackgroundColor", "text": "TextColor", "bold": "TextBoldColor",
    "cursor": "CursorColor", "selection": "SelectionColor",
}
for _c in ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]:
    COLOR_KEYS[_c] = f"ANSI{_c.capitalize()}Color"
    COLOR_KEYS[f"bright_{_c}"] = f"ANSIBright{_c.capitalize()}Color"

CURSOR = {"block": 0, "underline": 1, "bar": 2}
TITLE_KEYS = [
    "ShowRepresentedURLInTitle", "ShowRepresentedURLPathInTitle", "ShowActiveProcessInTitle",
    "ShowActiveProcessArgumentsInTitle", "ShowDimensionsInTitle", "ShowShellCommandInTitle",
    "ShowTTYNameInTitle", "ShowCommandKeyInTitle", "ShowWindowSettingsNameInTitle",
]
BELL_KEYS = {"audible": "Bell", "visual": "VisualBell", "badge": "BellBadge", "bounce": "BellBounce"}
SIMPLE_KEYS = {
    "letter_spacing": "FontWidthSpacing", "line_spacing": "FontHeightSpacing",
    "cursor_blink": "CursorBlink", "blur": "BackgroundBlur", "option_as_meta": "useOptionAsMetaKey",
    "bold_font": "UseBoldFonts", "bright_bold": "UseBrightBold", "antialias": "FontAntialias",
    "columns": "columnCount", "rows": "rowCount",
}


# ---------- colours, fonts and contrast (pure, testable) ----------

def parse_hex(value):
    """'#RRGGBB' or '#RRGGBBAA' -> (r, g, b, a) floats in 0..1."""
    h = value.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) not in (6, 8) or not re.fullmatch(r"[0-9a-fA-F]+", h):
        raise ValueError(f"not a hex colour: {value!r}")
    parts = [int(h[i:i + 2], 16) / 255 for i in range(0, len(h), 2)]
    return tuple(parts) if len(parts) == 4 else (*parts, 1.0)


def to_hex(rgba):
    return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02X}" for c in rgba[:3])


def luminance(rgba):
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgba[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def font_archive(name, size):
    """An archived NSFont as Terminal stores it. Built by hand so it also works for fonts
    only Terminal can load (SF Mono lives inside Terminal.app)."""
    return plistlib.dumps({
        "$version": 100000, "$archiver": "NSKeyedArchiver", "$top": {"root": UID(1)},
        "$objects": ["$null", {"NSSize": float(size), "NSfFlags": 16, "NSName": UID(2), "$class": UID(3)},
                     name, {"$classname": "NSFont", "$classes": ["NSFont", "NSObject"]}],
    }, fmt=plistlib.FMT_BINARY)


def read_font(data):
    objs = plistlib.loads(data)["$objects"]
    root = objs[1]
    return objs[root["NSName"].data], float(root["NSSize"])


def read_color(data):
    """(r, g, b, a) from an archived NSColor: sRGB components when present, else device RGB."""
    for o in plistlib.loads(data)["$objects"]:
        if isinstance(o, dict) and "NSComponents" in o:
            vals = [float(x) for x in o["NSComponents"].decode().strip("\x00").split()]
            return tuple(vals) if len(vals) == 4 else (*vals[:3], 1.0)
    for o in plistlib.loads(data)["$objects"]:
        if isinstance(o, dict) and "NSRGB" in o:
            vals = [float(x) for x in o["NSRGB"].decode().strip("\x00").split()]
            return (*vals[:3], vals[3] if len(vals) > 3 else 1.0)
    raise ValueError("no colour components in archive")


def archive_colors(colors):
    """{key: (r,g,b,a)} -> {key: archived NSColor bytes}, via one osascript call."""
    if not colors:
        return {}
    js = r'''ObjC.import("AppKit");
function run(argv) {
  var req = JSON.parse(argv[0]), out = {};
  for (var k in req) {
    var c = req[k];
    var col = $.NSColor.colorWithSRGBRedGreenBlueAlpha(c[0], c[1], c[2], c[3]);
    var d = $.NSKeyedArchiver.archivedDataWithRootObjectRequiringSecureCodingError(col, true, null);
    out[k] = d.base64EncodedStringWithOptions(0).js;
  }
  return JSON.stringify(out);
}'''
    res = subprocess.run(["osascript", "-l", "JavaScript", "-", json.dumps(colors)],
                         input=js, capture_output=True, text=True, check=True)
    return {k: base64.b64decode(v) for k, v in json.loads(res.stdout).items()}


def merge_spec(common, variant):
    out = dict(common)
    for k, v in variant.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = {**out[k], **v}
        else:
            out[k] = v
    return out


def apply_spec(profile, spec, archive=archive_colors):
    """Return a new profile dict with the spec's changes. See references/profile.md."""
    p = dict(profile)
    p.setdefault("type", "Window Settings")
    p.setdefault("ProfileCurrentVersion", 2.09)
    if "name" in spec:
        p["name"] = spec["name"]

    colors = {COLOR_KEYS.get(k, k): parse_hex(v) for k, v in spec.get("colors", {}).items() if k != "note"}
    if "background_alpha" in spec:
        bg = colors.get("BackgroundColor") or (read_color(p["BackgroundColor"]) if "BackgroundColor" in p else (0, 0, 0, 1))
        colors["BackgroundColor"] = (*bg[:3], float(spec["background_alpha"]))
    if colors:
        p.update(archive({k: list(v) for k, v in colors.items()}))

    if "font" in spec or "size" in spec:
        name, size = read_font(p["Font"]) if "Font" in p else ("Menlo-Regular", 12.0)
        p["Font"] = font_archive(spec.get("font", name), spec.get("size", size))
    if "cursor" in spec:
        p["CursorType"] = CURSOR[spec["cursor"]]
    for k, key in SIMPLE_KEYS.items():
        if k in spec:
            p[key] = spec[k]
    for k, v in spec.get("bell", {}).items():
        p[BELL_KEYS[k]] = bool(v)
    if spec.get("clean_title"):
        p.update({k: False for k in TITLE_KEYS})
    p.update(spec.get("raw", {}))
    return p


def safe_name(name):
    """Terminal names an imported profile after its file, so a profile name must also be a
    valid file name: no / or :."""
    return re.sub(r"[/:]", "-", name)


# ---------- Terminal access ----------

def osa(script, *args, lang="AppleScript"):
    cmd = ["osascript"] + (["-l", lang] if lang != "AppleScript" else []) + ["-", *map(str, args)]
    res = subprocess.run(cmd, input=script, capture_output=True, text=True)
    if res.returncode != 0:
        sys.exit(f"osascript failed: {res.stderr.strip()}")
    return res.stdout.rstrip("\n")


def terminal_prefs():
    out = subprocess.run(["defaults", "export", "com.apple.Terminal", "-"], capture_output=True, check=True).stdout
    return plistlib.loads(out)


def load_profile(path):
    with open(path, "rb") as f:
        return plistlib.load(f)


def save_profile(p, path):
    with open(path, "wb") as f:
        plistlib.dump(p, f)


WINDOWS_AS = r'''on run argv
  set AppleScript's text item delimiters to ""
  set out to ""
  tell application "Terminal"
    set allIds to id of every window
    repeat with k from 1 to count allIds
      set wid to item k of allIds
      if wid is not missing value then
        try
          set w to window id wid
          set tb to selected tab of w
          set b to bounds of w
          set out to out & wid & "|" & (name of current settings of tb) & "|" & (font name of tb) & "|" & (font size of tb) & "|" & (number of columns of tb) & "x" & (number of rows of tb) & "|" & (busy of tb) & "|" & (item 1 of b) & "," & (item 2 of b) & "|" & (name of w) & linefeed
        end try
      end if
    end repeat
  end tell
  return out
end run'''

GRID_AS = r'''on run argv
  set AppleScript's text item delimiters to ""
  set samplePath to item 1 of argv
  set n to ((count argv) - 1) div 7
  set out to ""
  repeat with i from 1 to n
    set b0 to 1 + (i - 1) * 7
    set f to item (b0 + 1) of argv
    set prof to item (b0 + 2) of argv
    set theLabel to item (b0 + 3) of argv
    set bx1 to (item (b0 + 4) of argv) as integer
    set by1 to (item (b0 + 5) of argv) as integer
    set bx2 to (item (b0 + 6) of argv) as integer
    set by2 to (item (b0 + 7) of argv) as integer
    tell application "Terminal" to set priorIds to id of every window
    do shell script "open " & quoted form of f
    set newId to missing value
    repeat 60 times
      delay 0.25
      tell application "Terminal" to set allIds to id of every window
      repeat with k from 1 to count allIds
        set x to item k of allIds
        if x is not missing value and priorIds does not contain x then set newId to x
      end repeat
      if newId is not missing value then exit repeat
    end repeat
    tell application "Terminal"
      if newId is missing value then
        set out to out & "-|" & prof & "|not found" & linefeed
      else
        set tb to selected tab of window id newId
        if (name of current settings of tb) is prof and (busy of tb) is false then
          set bounds of window id newId to {bx1, by1, bx2, by2}
          if samplePath is not "" then do script (quoted form of samplePath & " " & quoted form of theLabel) in tb
          delay 0.3
          set out to out & newId & "|" & prof & "|" & (number of columns of tb) & "x" & (number of rows of tb) & linefeed
        else
          set out to out & newId & "|" & prof & "|skipped: busy or other profile" & linefeed
        end if
      end if
    end tell
  end repeat
  return out
end run'''

PROMOTE_AS = r'''on run argv
  set AppleScript's text item delimiters to ""
  set f to item 1 of argv
  set pname to item 2 of argv
  set makeDefault to (item 3 of argv) is "1"
  set bounceName to item 4 of argv
  set oldName to pname & " (replaced)"
  set out to ""
  tell application "Terminal"
    set hadOld to (name of every settings set) contains pname
    set wasDefault to false
    set wasStartup to false
    if hadOld then
      set wasDefault to (name of default settings) is pname
      set wasStartup to (name of startup settings) is pname
      set name of settings set pname to oldName
    end if
    set priorIds to id of every window
  end tell
  do shell script "open " & quoted form of f
  set newId to missing value
  repeat 60 times
    delay 0.25
    tell application "Terminal" to set allIds to id of every window
    repeat with k from 1 to count allIds
      set x to item k of allIds
      if x is not missing value and priorIds does not contain x then set newId to x
    end repeat
    if newId is not missing value then exit repeat
  end repeat
  repeat 40 times
    tell application "Terminal" to set setNames to name of every settings set
    if setNames contains pname then exit repeat
    delay 0.25
  end repeat
  tell application "Terminal"
    if setNames does not contain pname then return "error|imported profile not found: " & pname
    if newId is not missing value then
      if (busy of selected tab of window id newId) is false then close window id newId
    end if
    set newSet to settings set pname
    if makeDefault or wasDefault then set default settings to newSet
    if makeDefault or wasStartup then set startup settings to newSet
    set allIds to id of every window
    repeat with k from 1 to count allIds
      set wid to item k of allIds
      if wid is not missing value then
        try
          set w to window id wid
          repeat with t in (every tab of w)
            set tn to name of current settings of t
            if tn is pname or tn is oldName then
              -- switching straight to a re-imported profile can leave the old font: go via another
              set current settings of t to settings set bounceName
              delay 0.3
              set current settings of t to newSet
              set out to out & "applied|" & wid & "|" & (name of w) & linefeed
            end if
          end repeat
        end try
      end if
    end repeat
    if hadOld then delete settings set oldName
    set out to out & "default|" & (name of default settings) & linefeed
  end tell
  return out
end run'''

CLEANUP_AS = r'''on run argv
  set AppleScript's text item delimiters to ""
  set prefix to item 1 of argv
  set out to ""
  tell application "Terminal"
    set defName to name of default settings
    set startName to name of startup settings
    repeat with k from 2 to count argv
      set wid to (item k of argv) as integer
      try
        set tb to selected tab of window id wid
        if (busy of tb) is false and (name of current settings of tb) starts with prefix then
          close window id wid
          set out to out & "closed|" & wid & linefeed
        else
          set out to out & "kept|" & wid & "|busy or not a comparison window" & linefeed
        end if
      on error
        set out to out & "gone|" & wid & linefeed
      end try
    end repeat
    set inUse to {}
    set allIds to id of every window
    repeat with k from 1 to count allIds
      set wid to item k of allIds
      if wid is not missing value then
        try
          repeat with t in (every tab of window id wid)
            set end of inUse to (name of current settings of t)
          end repeat
        end try
      end if
    end repeat
    set names to name of every settings set
    repeat with k from 1 to count names
      set n to item k of names
      if n starts with prefix then
        if n is defName or n is startName or inUse contains n then
          set out to out & "kept profile|" & n & "|default or in use" & linefeed
        else
          delete settings set n
          set out to out & "deleted|" & n & linefeed
        end if
      end if
    end repeat
  end tell
  return out
end run'''

SCREENS_JS = r'''ObjC.import("AppKit");
function run(argv) {
  var ss = $.NSScreen.screens, out = [];
  for (var i = 0; i < ss.count; i++) {
    var f = ss.objectAtIndex(i).frame, v = ss.objectAtIndex(i).visibleFrame;
    out.push({x: f.origin.x, y: f.origin.y, w: f.size.width, h: f.size.height,
              vx: v.origin.x, vy: v.origin.y, vw: v.size.width, vh: v.size.height});
  }
  return JSON.stringify(out);
}'''


def screens():
    return json.loads(osa(SCREENS_JS, lang="JavaScript"))


def grid_bounds(screen, primary_h, n, cols):
    """Window bounds {x1,y1,x2,y2} in AppleScript coordinates (origin top-left of the
    primary display), filling the screen's visible area in a cols-wide grid."""
    rows = math.ceil(n / cols)
    left = screen["vx"]
    top = primary_h - (screen["vy"] + screen["vh"])
    w, h = int(screen["vw"] // cols), int(screen["vh"] // rows)
    out = []
    for i in range(n):
        c, r = i % cols, i // cols
        x1, y1 = int(left + c * w), int(top + r * h)
        out.append((x1, y1, x1 + w, y1 + h))
    return out


# ---------- commands ----------

def cmd_windows(a):
    prefs = terminal_prefs().get("Window Settings", {})
    rows = []
    for line in osa(WINDOWS_AS).splitlines():
        wid, prof, font, size, grid, busy, pos, title = (line.split("|", 7) + [""] * 8)[:8]
        stored = prefs.get(prof, {}).get("Font")
        tab_font = f"{font} {size}"
        if stored:
            pname, psize = read_font(stored)
            if pname == font and psize != int(psize) and int(psize) == int(float(size or 0)):
                tab_font += f" (AppleScript rounds down; drawn at {psize:g})"
        rows.append({"id": int(wid), "profile": prof, "tab_font": tab_font,
                     "profile_font": "%s %g" % read_font(stored) if stored else "",
                     "grid": grid, "busy": busy == "true", "position": pos, "title": title})
    print(json.dumps(rows, indent=1, ensure_ascii=False))


def cmd_export(a):
    """The file opens in Terminal as a profile named after the file, so name it after the profile."""
    prefs = terminal_prefs()
    ws = prefs.get("Window Settings", {})
    name = a.name or prefs.get("Default Window Settings")
    if name not in ws:
        sys.exit(f"no profile named {name!r}; have: {', '.join(ws)}")
    p = dict(ws[name], name=name, type="Window Settings")
    save_profile(p, a.output)
    print(a.output)


def cmd_build(a):
    spec = json.loads(Path(a.spec).read_text())
    save_profile(apply_spec(load_profile(a.base), spec), a.output)
    print(a.output)


def cmd_variants(a):
    data = json.loads(Path(a.variants).read_text())
    base = load_profile(a.base)
    out_dir = Path(a.dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = data.get("prefix", "")
    manifest = []
    for v in data["variants"]:
        v = dict(v)
        label = v.pop("label")
        spec = merge_spec(data.get("common", {}), v)
        spec["name"] = safe_name(prefix + label)
        path = out_dir / f"{spec['name']}.terminal"
        save_profile(apply_spec(base, spec), path)
        manifest.append({"file": str(path), "profile": spec["name"], "label": label})
    (out_dir / "manifest.json").write_text(json.dumps({"prefix": prefix, "profiles": manifest}, indent=1, ensure_ascii=False))
    print(out_dir / "manifest.json")


def cmd_contrast(a):
    p = load_profile(a.file)
    bg = read_color(p["BackgroundColor"])
    print(f"background {to_hex(bg)}  alpha {bg[3]:.2f}")
    for key in sorted(k for k in p if k.endswith("Color") and k not in ("BackgroundColor", "SelectionColor", "ANSIBlackColor")):
        c = read_color(p[key])
        r = contrast(c, bg)
        flag = "" if r >= 4.5 else ("  dim (fine for hints)" if r >= 3 else "  LOW")
        print(f"{key:24s} {to_hex(c)}  {r:4.1f}:1{flag}")


def cmd_grid(a):
    m = json.loads(Path(a.manifest).read_text())
    profiles = m["profiles"]
    if len(profiles) > a.cols * 2:
        sys.exit(f"{len(profiles)} profiles is more than fit; keep rounds to {a.cols * 2}")
    sc = screens()
    bounds = grid_bounds(sc[a.screen], sc[0]["h"], len(profiles), a.cols)
    sample = str(SAMPLES.get(a.sample, a.sample)) if a.sample else ""
    args = [sample]
    for p, b in zip(profiles, bounds):
        args += [p["file"], p["profile"], p["label"], *b]
    results = []
    for line in osa(GRID_AS, *args).splitlines():
        wid, prof, info = (line.split("|", 2) + ["", ""])[:3]
        results.append({"id": int(wid) if wid.isdigit() else None, "profile": prof, "grid": info})
    out = Path(a.manifest).with_name("windows.json")
    out.write_text(json.dumps(results, indent=1, ensure_ascii=False))
    print(json.dumps(results, indent=1, ensure_ascii=False))


def cmd_promote(a):
    name = load_profile(a.file)["name"]
    if safe_name(name) != name:
        sys.exit(f"profile name {name!r} can't contain / or : (Terminal names imports after the file)")
    if name == a.bounce:
        sys.exit("--bounce must name a different profile")
    with tempfile.TemporaryDirectory() as d:
        # Terminal takes the profile's name from the file name, not from the name inside it.
        f = Path(d) / f"{name}.terminal"
        shutil.copyfile(a.file, f)
        print(osa(PROMOTE_AS, str(f), name, "1" if a.default else "0", a.bounce))


def cmd_cleanup(a):
    ids = list(a.ids or [])
    if a.windows:
        ids += [r["id"] for r in json.loads(Path(a.windows).read_text()) if r.get("id")]
    print(osa(CLEANUP_AS, a.prefix, *ids))


def cmd_fonts(a):
    q = a.query.lower().replace(" ", "")
    for d in [Path.home() / "Library/Fonts", Path("/Library/Fonts")]:
        for f in sorted(d.glob("*")) if d.exists() else []:
            if q in f.name.lower().replace(" ", ""):
                ps = subprocess.run(["mdls", "-raw", "-name", "com_apple_ats_name_postscript", str(f)],
                                    capture_output=True, text=True).stdout
                names = re.findall(r'"([^"]+)"', ps)
                print(f"{f.name}\t{', '.join(names)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("windows").set_defaults(fn=cmd_windows)
    s = sub.add_parser("export"); s.add_argument("name", nargs="?"); s.add_argument("-o", "--output", required=True); s.set_defaults(fn=cmd_export)
    s = sub.add_parser("build"); s.add_argument("base"); s.add_argument("spec"); s.add_argument("-o", "--output", required=True); s.set_defaults(fn=cmd_build)
    s = sub.add_parser("variants"); s.add_argument("base"); s.add_argument("variants"); s.add_argument("-d", "--dir", required=True); s.set_defaults(fn=cmd_variants)
    s = sub.add_parser("contrast"); s.add_argument("file"); s.set_defaults(fn=cmd_contrast)
    s = sub.add_parser("grid"); s.add_argument("manifest"); s.add_argument("--sample", default="claude", help="claude, prose, a script path, or '' for none")
    s.add_argument("--screen", type=int, default=0, help="index of the display (0 is the one with the menu bar)"); s.add_argument("--cols", type=int, default=3); s.set_defaults(fn=cmd_grid)
    s = sub.add_parser("promote"); s.add_argument("file"); s.add_argument("--default", action="store_true"); s.add_argument("--bounce", default="Basic"); s.set_defaults(fn=cmd_promote)
    s = sub.add_parser("cleanup"); s.add_argument("--prefix", required=True); s.add_argument("--ids", type=int, nargs="*"); s.add_argument("--windows", help="windows.json written by grid"); s.set_defaults(fn=cmd_cleanup)
    s = sub.add_parser("fonts"); s.add_argument("query"); s.set_defaults(fn=cmd_fonts)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
