"""tt.py builds Terminal profiles correctly: hex parsing, contrast, font archives, every
spec key, variants and grid geometry. Colour archiving runs osascript, so the spec tests
use a stand-in; the one test of the real archiver runs only on macOS."""
import importlib.util
import json
import plistlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/terminal-theme/scripts/tt.py"
spec = importlib.util.spec_from_file_location("tt", SCRIPT)
tt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tt)


def fake_archive(colors):
    """Stands in for the osascript archiver: stores the components as an sRGB-style archive."""
    out = {}
    for k, (r, g, b, a) in colors.items():
        out[k] = plistlib.dumps({"$objects": ["$null", {"NSComponents": f"{r} {g} {b} {a}".encode(), "NSColorSpace": 1}]})
    return out


class Colours(unittest.TestCase):
    def test_parse_hex_forms(self):
        self.assertEqual(tt.parse_hex("#FFFFFF"), (1.0, 1.0, 1.0, 1.0))
        self.assertEqual(tt.parse_hex("000"), (0.0, 0.0, 0.0, 1.0))
        r, g, b, a = tt.parse_hex("#13263080")
        self.assertAlmostEqual(a, 128 / 255)
        self.assertEqual(tt.to_hex((r, g, b, a)), "#132630")

    def test_parse_hex_rejects_junk(self):
        for bad in ["#12345", "blue", "#GGGGGG"]:
            with self.assertRaises(ValueError):
                tt.parse_hex(bad)

    def test_contrast_extremes(self):
        self.assertAlmostEqual(tt.contrast(tt.parse_hex("#FFFFFF"), tt.parse_hex("#000000")), 21.0, places=1)
        self.assertAlmostEqual(tt.contrast(tt.parse_hex("#777777"), tt.parse_hex("#777777")), 1.0)

    def test_palettes_meet_contrast(self):
        data = json.loads((SCRIPT.parents[1] / "assets/palettes.json").read_text())
        for name, p in data["palettes"].items():
            bg = tt.parse_hex(p["background"])
            self.assertGreaterEqual(tt.contrast(tt.parse_hex(p["text"]), bg), 11, name)
            self.assertGreaterEqual(tt.contrast(tt.parse_hex(p["bold"]), bg), 7, name)
            self.assertGreaterEqual(tt.contrast(tt.parse_hex(p["bright_black"]), bg), 4, name)
            for k, v in data["accents"].items():
                self.assertGreaterEqual(tt.contrast(tt.parse_hex(v), bg), 4.5, f"{name} {k}")


class Fonts(unittest.TestCase):
    def test_round_trip_fractional_size(self):
        self.assertEqual(tt.read_font(tt.font_archive("VictorMono-Regular", 14.75)), ("VictorMono-Regular", 14.75))


class ApplySpec(unittest.TestCase):
    base = {"name": "Base", "type": "Window Settings", "Font": tt.font_archive("Menlo-Regular", 12)}

    def apply(self, spec):
        return tt.apply_spec(self.base, spec, archive=fake_archive)

    def test_name_font_and_size(self):
        p = self.apply({"name": "X", "font": "SFMono-Regular"})
        self.assertEqual(p["name"], "X")
        self.assertEqual(tt.read_font(p["Font"]), ("SFMono-Regular", 12.0))
        self.assertEqual(tt.read_font(self.apply({"size": 15})["Font"]), ("Menlo-Regular", 15.0))

    def test_colour_aliases_and_note_ignored(self):
        p = self.apply({"colors": {"background": "#132630", "bright_black": "#6F8B95", "note": "ignored"}})
        self.assertIn("BackgroundColor", p)
        self.assertIn("ANSIBrightBlackColor", p)
        self.assertEqual(tt.to_hex(tt.read_color(p["BackgroundColor"])), "#132630")

    def test_background_alpha_keeps_hue(self):
        p = self.apply({"colors": {"background": "#132630"}})
        q = tt.apply_spec(p, {"background_alpha": 0.95}, archive=fake_archive)
        c = tt.read_color(q["BackgroundColor"])
        self.assertEqual(tt.to_hex(c), "#132630")
        self.assertAlmostEqual(c[3], 0.95)

    def test_simple_keys(self):
        p = self.apply({"cursor": "bar", "cursor_blink": True, "letter_spacing": 1.05, "line_spacing": 1.1,
                        "blur": 0.5, "option_as_meta": False, "columns": 100, "rows": 40})
        self.assertEqual((p["CursorType"], p["CursorBlink"]), (2, True))
        self.assertEqual((p["FontWidthSpacing"], p["FontHeightSpacing"]), (1.05, 1.1))
        self.assertEqual((p["BackgroundBlur"], p["useOptionAsMetaKey"]), (0.5, False))
        self.assertEqual((p["columnCount"], p["rowCount"]), (100, 40))

    def test_bell_and_title(self):
        p = self.apply({"bell": {"audible": False, "visual": False, "badge": True, "bounce": True}, "clean_title": True})
        self.assertEqual((p["Bell"], p["VisualBell"], p["BellBadge"], p["BellBounce"]), (False, False, True, True))
        self.assertTrue(all(p[k] is False for k in tt.TITLE_KEYS))

    def test_base_untouched(self):
        self.apply({"name": "Y", "size": 20})
        self.assertEqual(self.base["name"], "Base")
        self.assertEqual(tt.read_font(self.base["Font"]), ("Menlo-Regular", 12.0))

    def test_merge_spec_is_deep_for_dicts(self):
        m = tt.merge_spec({"colors": {"text": "#FFFFFF"}, "size": 14}, {"colors": {"bold": "#000000"}, "size": 15})
        self.assertEqual(m, {"colors": {"text": "#FFFFFF", "bold": "#000000"}, "size": 15})


class Variants(unittest.TestCase):
    def test_variants_write_profiles_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            tt.save_profile(ApplySpec.base, d / "base.terminal")
            (d / "v.json").write_text(json.dumps({"prefix": "Size · ", "common": {"line_spacing": 1.1},
                                                  "variants": [{"label": "15 pt (now)", "size": 15},
                                                               {"label": "14.5/a", "size": 14.5}]}))
            tt.main(["variants", str(d / "base.terminal"), str(d / "v.json"), "-d", str(d / "out")])
            m = json.loads((d / "out/manifest.json").read_text())
            self.assertEqual([p["profile"] for p in m["profiles"]], ["Size · 15 pt (now)", "Size · 14.5-a"])
            second = tt.load_profile(m["profiles"][1]["file"])
            self.assertEqual(second["name"], "Size · 14.5-a")
            self.assertEqual(second["FontHeightSpacing"], 1.1)
            self.assertEqual(Path(m["profiles"][1]["file"]).name, "Size · 14.5-a.terminal")


def archived(obj):
    return plistlib.dumps({"$objects": ["$null", obj]})


class StoredColours(unittest.TestCase):
    """Terminal's own profiles store greys (Pro) and no colours at all (Basic)."""

    def test_nswhite_with_and_without_alpha(self):
        self.assertEqual(tt.read_color(archived({"NSWhite": b"0 0.85\x00", "NSColorSpace": 3})), (0.0, 0.0, 0.0, 0.85))
        self.assertEqual(tt.read_color(archived({"NSWhite": b"0.5\x00", "NSColorSpace": 3})), (0.5, 0.5, 0.5, 1.0))

    def test_rgb_with_alpha_and_grey_components(self):
        self.assertEqual(tt.read_color(archived({"NSRGB": b"0.2 0.1 0.1 0.65\x00"})), (0.2, 0.1, 0.1, 0.65))
        self.assertEqual(tt.read_color(archived({"NSComponents": b"0.3 0.9"})), (0.3, 0.3, 0.3, 0.9))

    def test_named_colour_is_refused(self):
        with self.assertRaises(ValueError):
            tt.read_color(archived({"NSCatalogName": "System", "NSColorName": "textColor"}))

    def test_missing_colours_fall_back_by_appearance(self):
        self.assertEqual(tt.profile_color({}, "BackgroundColor", dark=True), ((0.0, 0.0, 0.0, 1.0), False))
        self.assertEqual(tt.profile_color({}, "TextColor", dark=False), ((0.0, 0.0, 0.0, 1.0), False))
        self.assertEqual(tt.profile_color({}, "ANSIRedColor", dark=False), (None, False))

    def test_translucency_on_a_profile_without_colours_keeps_its_background(self):
        p = tt.apply_spec({"name": "Basic"}, {"background_alpha": 0.9}, archive=fake_archive, dark=False)
        self.assertEqual(tt.to_hex(tt.read_color(p["BackgroundColor"])), "#FFFFFF")


class Guards(unittest.TestCase):
    """Nothing that deletes or replaces profiles runs on a vague target."""

    def setUp(self):
        self._osa, self._existing = tt.osa, tt.existing_profiles
        self.calls = []
        tt.osa = lambda script, *args, **kw: self.calls.append(args) or ""

    def tearDown(self):
        tt.osa, tt.existing_profiles = self._osa, self._existing

    def test_cleanup_refuses_empty_or_short_prefix(self):
        tt.existing_profiles = lambda: ["Basic", "Size · a"]
        for bad in ["", "  ", "Sz"]:
            with self.assertRaises(SystemExit):
                tt.main(["cleanup", "--prefix", bad])
        self.assertEqual(self.calls, [])

    def test_cleanup_refuses_prefix_matching_built_in_profiles(self):
        tt.existing_profiles = lambda: ["Basic", "Size · a"]
        with self.assertRaises(SystemExit):
            tt.main(["cleanup", "--prefix", "Bas"])
        self.assertEqual(self.calls, [])

    def test_variants_need_a_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            tt.save_profile(ApplySpec.base, d / "base.terminal")
            (d / "v.json").write_text(json.dumps({"variants": [{"label": "a"}]}))
            with self.assertRaises(SystemExit):
                tt.main(["variants", str(d / "base.terminal"), str(d / "v.json"), "-d", str(d / "out")])

    def promote(self, existing, *flags, name="My Profile"):
        tt.existing_profiles = lambda: existing
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.terminal"
            tt.save_profile(dict(ApplySpec.base, name=name), f)
            tt.main(["promote", str(f), *flags])

    def test_promote_will_not_replace_an_existing_profile_by_default(self):
        with self.assertRaises(SystemExit):
            self.promote(["Basic", "My Profile"])
        self.assertEqual(self.calls, [])

    def test_promote_replaces_only_with_the_flag(self):
        self.promote(["Basic", "My Profile"], "--replace")
        self.assertEqual(self.calls[0][1:], ("My Profile", "0", "Basic"))

    def test_promote_bounces_through_another_profile_when_basic_is_missing(self):
        self.promote(["Pro", "Ocean"], name="Tidepool")
        self.assertEqual(self.calls[0][3], "Pro")
        self.assertTrue(self.calls[0][0].endswith("/Tidepool.terminal"))


class Grid(unittest.TestCase):
    def test_bounds_fill_primary_below_menu_bar(self):
        screen = {"vx": 0, "vy": 0, "vw": 1920, "vh": 1055}
        b = tt.grid_bounds(screen, primary_h=1080, n=6, cols=3)
        self.assertEqual(b[0], (0, 25, 640, 552))
        self.assertEqual(b[5], (1280, 552, 1920, 1079))

    def test_bounds_on_a_screen_left_of_primary(self):
        screen = {"vx": -1680, "vy": 30, "vw": 1680, "vh": 1020}
        b = tt.grid_bounds(screen, primary_h=1080, n=2, cols=3)
        self.assertEqual(b[0][:2], (-1680, 30))
        self.assertEqual(b[1][0], -1120)


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("osascript"), "needs macOS")
class RealArchiver(unittest.TestCase):
    def test_srgb_round_trip(self):
        data = tt.archive_colors({"BackgroundColor": [0x13 / 255, 0x26 / 255, 0x30 / 255, 0.95]})
        c = tt.read_color(data["BackgroundColor"])
        self.assertEqual(tt.to_hex(c), "#132630")
        self.assertAlmostEqual(c[3], 0.95, places=3)


if __name__ == "__main__":
    unittest.main()
