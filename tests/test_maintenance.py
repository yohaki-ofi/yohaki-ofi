import contextlib
import gc
import io
import json
import tempfile
import unittest
import weakref
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from unittest.mock import patch

import yaml

import build
from card import data, links, works
from card.kit import NARROW, Kit
from card.log import languages
from card.measure import Face


class SafeBuild(unittest.TestCase):
    def test_missing_snapshot_does_not_become_zero_activity(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(FileNotFoundError):
            data.load(Path(folder) / "missing.json")

    def test_malformed_snapshot_fails_before_writing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "stats.json"
            snapshot.write_text(json.dumps({"fetched": "not-a-date"}))
            with self.assertRaisesRegex(ValueError, "fetched"):
                build.main(["--stats", str(snapshot), "--out", str(Path(folder) / "out")])
            self.assertFalse((Path(folder) / "out").exists())

    def test_negative_contributions_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "stats.json"
            snapshot.write_text(json.dumps({"days": {"2026-12-04": -1}}))
            with self.assertRaisesRegex(ValueError, "days"):
                data.load(snapshot)

    def test_text_measurement_cache_does_not_retain_discarded_fonts(self):
        face = Face(build.ROOT / "fonts/geist.ttf", 400)
        face.width("Yohaki", 14)
        reference = weakref.ref(face)
        del face
        gc.collect()
        self.assertIsNone(reference())

    def test_interrupted_snapshot_replace_preserves_previous_json(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "stats.json"
            snapshot.write_text('{"year": 2026}\n')
            with patch("os.replace", side_effect=OSError("disk error")), self.assertRaises(OSError):
                data.save(snapshot, {"year": 2027})
            self.assertEqual(json.loads(snapshot.read_text()), {"year": 2026})
            self.assertEqual(list(Path(folder).iterdir()), [snapshot])

    def test_check_fetch_is_rejected_without_changing_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "stats.json"
            snapshot.write_text('{"year": 2026}\n')
            with patch.object(data, "fetch", return_value={}), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                build.main(["--check", "--fetch", "--stats", str(snapshot), "--out", folder])
            self.assertEqual(snapshot.read_text(), '{"year": 2026}\n')

    def test_failed_render_preserves_snapshot_and_existing_readme(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "stats.json"
            snapshot.write_text('{"year": 2026}\n')
            readme = Path(folder) / "README.md"
            readme.write_text("previous good build")
            with patch.object(data, "fetch", return_value={}), patch.object(
                build, "render_all", side_effect=ValueError("missing glyph")
            ), self.assertRaisesRegex(ValueError, "missing glyph"):
                build.main(["--fetch", "--stats", str(snapshot), "--out", folder])
            self.assertEqual(snapshot.read_text(), '{"year": 2026}\n')
            self.assertEqual(readme.read_text(), "previous good build")

    def test_alternate_output_does_not_refresh_source_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            snapshot = Path(folder) / "source.json"
            snapshot.write_text('{"year": 2026}\n')
            output = Path(folder) / "preview"
            with patch.object(data, "fetch", return_value={"year": 2027}), patch.object(
                build, "render_all", return_value={"README.md": "preview"}
            ), contextlib.redirect_stdout(io.StringIO()):
                build.main(["--fetch", "--stats", str(snapshot), "--out", str(output)])
            self.assertEqual(json.loads(snapshot.read_text()), {"year": 2026})
            self.assertEqual(json.loads((output / "stats.json").read_text()), {"year": 2027})


class WorkSelection(unittest.TestCase):
    def setUp(self):
        self.repos = [
            {"owner": "yohaki-ofi", "name": "kit", "stars": 2},
            {"owner": "yhk-atelier", "name": "kit", "stars": 3},
            {"owner": "yhk-atelier", "name": "yohaki-ofi", "stars": 1},
            {"owner": "yohaki-ofi", "name": "yohaki-ofi", "stars": 0},
        ]

    def test_full_name_pin_and_hide_do_not_affect_another_owner(self):
        result = works.pick(self.repos, "yohaki-ofi", {
            "pin": ["YOHaki-ofi/kit"], "hide": ["yhk-atelier/kit"]
        })
        self.assertEqual([(repo["owner"], repo["name"]) for repo in result],
                         [("yohaki-ofi", "kit"), ("yhk-atelier", "yohaki-ofi")])

    def test_numbers_only_exclude_the_actual_profile_repository(self):
        result = data.numbers({"repos": self.repos}, "yohaki-ofi", date(2026, 11, 5), date(2026, 12, 4))
        self.assertEqual(len(result.works), 3)


class SafeLinks(unittest.TestCase):
    def test_links_reject_executable_local_and_credential_urls(self):
        for url in ("javascript:alert(1)", "file:///etc/passwd", "https://user:password@example.com", "/local", "https://"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                links.resolve({"url": url})

    def test_https_and_email_are_supported(self):
        for url in ("https://example.com/a", "mailto:hello@example.com"):
            self.assertEqual(links.resolve({"url": url})["url"], url)


class ConfigValidation(unittest.TestCase):
    def test_invalid_fields_report_their_location(self):
        cases = [
            ("login", "../other"),
            ("timezone", "Not/AZone"),
            ("works.max", -1),
            ("works.max", True),
            ("sections", ["ticket", "ticket"]),
            ("sections", ["typo"]),
            ("palette.ink", "red;display:none"),
            ("postcard.written", "yesterday"),
            ("identity.role", None),
            ("orgs", "yhk-atelier"),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config.yml"
            for field, value in cases:
                config = build.load_config()
                target = config
                parts = field.split(".")
                for part in parts[:-1]:
                    target = target[part]
                target[parts[-1]] = value
                path.write_text(yaml.safe_dump(config), encoding="utf-8")
                with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, field):
                    build.load_config(path)

    def test_snapshot_age_is_reported_without_inventing_activity(self):
        notes = build.notes(build.load_config(), date(2026, 12, 4), {"fetched": "2026-11-30"})
        self.assertTrue(any("2026-11-30" in note for note in notes))


class GrowingLogbook(unittest.TestCase):
    def test_multiline_language_legend_reserves_its_height(self):
        numbers = data.numbers({"languages": {"TypeScript": 25, "JavaScript": 25, "Python": 25, "Rust": 25}},
                               "yohaki-ofi", date(2026, 11, 5), date(2026, 12, 4))
        _, height = languages(Kit(build.load_config(), NARROW), numbers, 268, False)
        self.assertEqual(height, 78)

    def test_fractional_other_language_keeps_svg_valid(self):
        files = build.render_all(build.load_config(), date(2026, 12, 4), {"languages": {"Rust": 994, "Python": 6}})
        for name, content in files.items():
            if name.endswith(".svg"):
                with self.subTest(name=name):
                    ET.fromstring(content)
