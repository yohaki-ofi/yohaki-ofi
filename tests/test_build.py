import re
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

import build
from card import data, links, tags, works
from card.kit import Kit
from card.measure import SHORT_WORDS, Face, MissingGlyph, Stack, wrap

ROOT = Path(__file__).resolve().parent.parent
SVG = "{http://www.w3.org/2000/svg}"
OPENED = date(2026, 11, 5)
TODAY = date(2026, 11, 29)


def stats(*active: str, year_total: int = 0, **extra) -> dict:
    return {"year": 2026, "year_total": year_total, "days": {d: 1 for d in active}, **extra}


class Numbers(unittest.TestCase):
    def numbers(self, s, today=TODAY):
        return data.numbers(s, "yohaki-ofi", OPENED, today)

    def test_day_counts_from_the_first_day(self):
        self.assertEqual(self.numbers(stats(), OPENED).day, 1)
        self.assertEqual(self.numbers(stats()).day, 25)

    def test_empty_today_does_not_break_the_streak(self):
        s = stats("2026-11-27", "2026-11-28")
        self.assertEqual(self.numbers(s).streak, 2)
        self.assertEqual(self.numbers(s, date(2026, 11, 30)).streak, 0)

    def test_longest_run(self):
        s = stats("2026-10-01", "2026-10-02", "2026-10-03", "2026-11-28")
        self.assertEqual(self.numbers(s).longest, 3)

    def test_spark_is_thirty_days_ending_today(self):
        n = self.numbers(stats("2026-11-29", "2026-10-30"))
        self.assertEqual(len(n.spark), 30)
        self.assertEqual(n.spark[-1], (TODAY, 1))
        self.assertEqual(n.spark[0][0], date(2026, 10, 31))

    def test_status_follows_the_last_working_day(self):
        self.assertEqual(self.numbers(stats("2026-11-27")).status[0], "at the bench")
        self.assertEqual(self.numbers(stats("2026-11-10")).status[0], "nearby")
        self.assertEqual(self.numbers(stats()).status[0], "away")

    def test_profile_repository_is_not_a_work(self):
        repos = [{"name": "yohaki-ofi", "stars": 0, "description": "", "language": "", "pushed": ""},
                 {"name": "studio", "stars": 3, "description": "", "language": "", "pushed": ""}]
        n = self.numbers(stats(repos=repos))
        self.assertEqual([r["name"] for r in n.works], ["studio"])
        self.assertEqual(n.stars, 3)

    def test_last_years_total_is_not_shown_in_january(self):
        self.assertEqual(self.numbers(stats(year_total=40), date(2027, 1, 2)).year_total, 0)


class Render(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = build.load_config()
        cls.files = build.render_all(cls.config, TODAY, stats("2026-11-05", "2026-11-28", "2026-11-29", year_total=8))

    def svgs(self):
        return [(name, text) for name, text in self.files.items() if name.endswith(".svg")]

    def test_every_piece_is_built(self):
        names = {f"assets/{piece}-{size}.svg"
                 for piece in ("ticket", "log", "postcard") for size in ("wide", "mid", "narrow")}
        names |= {f"assets/tag-{link['slug']}-{shelf}.svg"
                  for link in links.resolve_all(self.config["links"]) for shelf in tags.SHELVES}
        self.assertEqual(set(self.files) - {"README.md"}, names)

    def test_svgs_are_valid_with_a_title(self):
        for name, svg in self.svgs():
            with self.subTest(name):
                root = ET.fromstring(svg)
                self.assertEqual(root.tag, SVG + "svg")
                self.assertIsNotNone(root.find(SVG + "title"))
                self.assertIsNotNone(root.find(SVG + "foreignObject"))

    def test_inline_svgs_carry_their_namespace(self):
        for name, svg in self.svgs():
            inner = svg.split("<foreignObject", 1)[1]
            for tag in re.findall(r"<svg\b[^>]*>", inner):
                self.assertIn('xmlns="http://www.w3.org/2000/svg"', tag, name)

    def test_fonts_are_embedded_and_nothing_is_fetched(self):
        for name, svg in self.svgs():
            families = set(re.findall(r"@font-face\{font-family:(\w)", svg))
            named = set(re.findall(r"[\s:,]([GMBK])\s*,", svg.split("</style>")[0].split("format('woff2')}")[-1]))
            self.assertTrue(named <= families, (name, named - families))
            self.assertEqual(re.findall(r"url\((?!data:|#)([^)]+)\)", svg), [], name)

    def test_sizes(self):
        expected = {"wide": "846", "mid": "556", "narrow": "360"}
        for name, svg in self.svgs():
            if "/tag-" not in name:
                size = name.rsplit("-", 1)[-1].removesuffix(".svg")
                self.assertEqual(ET.fromstring(svg).get("width"), expected[size], name)
            self.assertLess(len(svg.encode()), 120_000, name)
        # tags and the ticket never embed bold mono when only regular mono is used
        for name in ("assets/ticket-wide.svg", "assets/tag-ko-fi-wide.svg"):
            self.assertEqual(self.files[name].count("font-family:M;font-weight:600"), 0, name)

    def test_a_row_of_tags_is_as_wide_as_the_pass(self):
        found = links.resolve_all(self.config["links"])
        for shelf in tags.SHELVES.values():
            widths = [int(ET.fromstring(self.files[f"assets/tag-{link['slug']}-{shelf.name}.svg"]).get("width"))
                      for link in found]
            at = 0
            for k in tags.rows(len(found), shelf.most):
                if k > 1:
                    self.assertEqual(sum(widths[at:at + k]), shelf.column, shelf.name)
                at += k

    def test_the_whole_carry_on_is_packed(self):
        for size in ("wide", "mid", "narrow"):
            name = f"assets/ticket-{size}.svg"
            svg = self.files[name]
            self.assertEqual(len(re.findall(r'class="tag"', svg)), len(self.config["ticket"]["carry_on"]), name)

    def test_the_pass_says_where_i_am(self):
        for size in ("wide", "mid", "narrow"):
            svg = self.files[f"assets/ticket-{size}.svg"]
            self.assertIn("At the bench", svg)
            self.assertNotIn("Streak", svg)  # the numbers live in the logbook

    def test_the_logbook_has_the_numbers(self):
        for size in ("wide", "mid", "narrow"):
            svg = self.files[f"assets/log-{size}.svg"]
            for text in ("2026 · Logbook", "Contributions", "Repositories", "Stars", "Followers", "Longest streak",
                         "3 of 25 days", "5 Nov 2026", "Stamp card"):
                self.assertIn(text, svg, (size, text))
            self.assertNotIn("YHK Atelier Line", svg)  # the notebook is not a railway line
            self.assertIn("</svg>Yohaki</div>", svg, size)  # the numbers are the account's, so is the name
            self.assertNotIn("</svg>YHK Atelier</div>", svg, size)
            # three stamps, the first on the atelier's first day, and the ring of today
            self.assertEqual(svg.count('class="sc-n done"'), 3, size)
            self.assertIn('class="sc-n done">5<', svg)
            self.assertEqual(svg.count('class="sc-today"'), 1, size)
            self.assertNotIn("Languages", svg)  # one language says nothing yet
            self.assertNotIn('class="wk-entry', svg)

    def test_the_stamp_card_starts_on_a_monday(self):
        svg = self.files["assets/log-wide.svg"]
        days = re.findall(r'class="sc-n[^"]*">(\d+)<', svg)
        self.assertEqual(len(days), 35)
        self.assertEqual(days[0], "26")  # Monday 26 October 2026, four weeks before this one
        self.assertEqual(days[-1], "29")  # Sunday 29 November: today ends the card

    def test_postcard_carries_every_ps_and_todays_postmark(self):
        for name in ("assets/postcard-wide.svg", "assets/postcard-mid.svg", "assets/postcard-narrow.svg"):
            svg = self.files[name]
            self.assertEqual(svg.count('class="pc-q"'), len(self.config["postcard"]["ps"]), name)
            self.assertIn("29 NOV", svg, name)
            self.assertIn("DAY 025", svg, name)
            self.assertIn("— the atelier", svg, name)
            self.assertNotIn("YHK Atelier Line", svg, name)

    def test_the_stamp_follows_the_season(self):
        from card.postcard import season
        self.assertEqual([season(date(2026, m, 1)) for m in (1, 4, 7, 10, 12)], list("冬春夏秋冬"))
        self.assertIn("秋</text>", self.files["assets/postcard-wide.svg"])

    def test_postcard_without_ps_builds_without_an_empty_row(self):
        config = build.load_config()
        config["postcard"]["ps"] = []
        files = build.render_all(config, TODAY)
        for size in ("wide", "mid", "narrow"):
            svg = files[f"assets/postcard-{size}.svg"]
            self.assertNotIn('class="pc-row pc-ps"', svg)
            self.assertNotIn("animation:ps ", svg)
            self.assertLess(int(ET.fromstring(svg).get("height")),
                            int(ET.fromstring(self.files[f"assets/postcard-{size}.svg"]).get("height")))

    def test_single_ps_stays_visible_without_rotation(self):
        config = build.load_config()
        config["postcard"]["ps"] = config["postcard"]["ps"][:1]
        files = build.render_all(config, TODAY)
        for size in ("wide", "mid", "narrow"):
            svg = files[f"assets/postcard-{size}.svg"]
            self.assertEqual(svg.count('class="pc-q"'), 1)
            self.assertNotIn("animation:ps ", svg)
            self.assertNotIn('class="ps-dots"', svg)

    def test_postcard_alt_includes_the_written_date_and_every_ps(self):
        config = build.load_config()
        config["postcard"]["written"] = date(2026, 11, 30)
        readme = build.render_all(config, TODAY)["README.md"]
        self.assertIn("Written 30 November 2026.", readme)
        for quote in self.config["postcard"]["ps"]:
            self.assertIn(quote["text"], readme)
            self.assertIn(quote["by"], readme)

    def test_rendering_is_deterministic(self):
        again = build.render_all(self.config, TODAY, stats("2026-11-05", "2026-11-28", "2026-11-29", year_total=8))
        self.assertEqual(again, self.files)

    def test_readme_picks_pieces_by_width(self):
        readme = self.files["README.md"]
        for piece in ("ticket", "log", "postcard"):
            for size in ("wide", "mid", "narrow"):
                self.assertRegex(readme, rf"{piece}-{size}\.svg\?v=[0-9a-f]{{10}}")

    def test_readme_links_every_tag_with_nothing_between_them(self):
        readme = self.files["README.md"]
        for link in links.resolve_all(self.config["links"]):
            s = link["slug"]
            self.assertRegex(readme, rf'<a\s+href="{re.escape(link["url"])}"><picture>'
                                     rf'<source media="\(max-width: 879px\)" srcset="[^"]+tag-{s}-narrow\.svg\?v=\w+">'
                                     rf'<source media="\(max-width: 1159px\)" srcset="[^"]+tag-{s}-mid\.svg\?v=\w+">'
                                     rf'<source media="\(max-width: 1279px\)" srcset="[^"]+tag-{s}-laptop\.svg\?v=\w+">'
                                     rf'<img src="[^"]+tag-{s}-wide\.svg\?v=\w+" align="top" alt="[^"]+"></picture></a>')
        row = readme[readme.index('<p align="center">'):]
        row = row[:row.index("</p>")]
        # outside the tags themselves there is no text at all, not even a space, nor broken </a\n> end tags
        self.assertEqual(re.sub(r"<[^>]+>", "", row).strip(), "")
        self.assertNotRegex(row, r"</a>\s+<a")
        self.assertNotIn("</a\n", row)


REPO = {"name": "yhk-studio", "owner": "yhk-atelier", "url": "https://github.com/yhk-atelier/yhk-studio",
        "description": "A studio where tools and models build together.", "stars": 3,
        "pushed": "2026-11-20", "language": "Rust", "archived": False}


class Growth(unittest.TestCase):
    """What happens as the profile grows: more links, public works, other words."""

    def test_links_are_read_from_the_address(self):
        cases = {
            "https://t.me/yohaki_ofi": ("Telegram", "telegram", "@yohaki_ofi"),
            "https://www.reddit.com/user/yohaki-ofi/": ("Reddit", "reddit", "u/yohaki-ofi"),
            "https://bsky.app/profile/yohaki.bsky.social": ("Bluesky", "bluesky", "@yohaki.bsky.social"),
            "https://x.com/yohaki": ("X", "x", "@yohaki"),
            "https://www.youtube.com/@yohaki": ("YouTube", "youtube", "@yohaki"),
            "https://polar.sh/yhk-atelier": ("Polar", "polar", "polar.sh/yhk-atelier"),
            "https://boosty.to/yohaki": ("Boosty", None, "boosty.to/yohaki"),
            "mailto:hi@example.com": ("Email", "mail", "hi@example.com"),
            "https://example.com/notes/": ("example.com", "web", "example.com/notes"),
        }
        for url, expected in cases.items():
            r = links.resolve({"url": url})
            self.assertEqual((r["label"], r["icon"], r["handle"]), expected, url)

    def test_the_config_overrides_what_is_read(self):
        r = links.resolve({"url": "https://github.com/yhk-atelier", "label": "YHK Atelier", "icon": "star"})
        self.assertEqual((r["label"], r["icon"], r["handle"], r["slug"]),
                         ("YHK Atelier", "star", "github.com/yhk-atelier", "yhk-atelier"))

    def test_an_unknown_mark_is_named(self):
        with self.assertRaisesRegex(ValueError, "no mark called 'myspace'"):
            links.resolve({"url": "https://example.com", "icon": "myspace"})

    def test_numbered_labels_do_not_overwrite_an_existing_asset(self):
        entries = [{"url": "https://example.com", "label": label}
                   for label in ("Letter", "Letter", "Letter-2")]
        slugs = [link["slug"] for link in links.resolve_all(entries)]
        self.assertEqual(slugs, ["letter", "letter-2", "letter-2-2"])

    def test_quoted_postcard_date_loads_like_an_unquoted_date(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config.yml"
            for value in ('"2026-11-30"', '2026-11-30'):
                with self.subTest(value=value):
                    source = (ROOT / "config.yml").read_text(encoding="utf-8")
                    config.write_text(re.sub(r"(?m)^  written:.*$", f"  written: {value}", source), encoding="utf-8")
                    self.assertEqual(build.load_config(config)["postcard"]["written"],
                                     date(2026, 11, 30))

    def test_two_links_to_one_site_get_two_files(self):
        slugs = [r["slug"] for r in links.resolve_all([{"url": "https://t.me/a"}, {"url": "https://t.me/b"}])]
        self.assertEqual(slugs, ["telegram", "telegram-2"])

    def test_every_drawn_mark_is_known_to_both_sides(self):
        self.assertEqual(links.DRAWN, set(tags.DRAWN_MARKS))

    def test_tags_sit_in_even_rows(self):
        self.assertEqual([tags.rows(n) for n in range(1, 9)],
                         [[1], [2], [3], [2, 2], [3, 2], [3, 3], [3, 2, 2], [3, 3, 2]])

    def test_every_row_ends_where_the_pass_ends(self):
        for shelf in tags.SHELVES.values():
            for count in range(1, 12):
                plan = tags.plan(count, shelf)
                self.assertEqual(len(plan), count)
                at = 0
                for k in tags.rows(count, shelf.most):
                    row = plan[at:at + k]
                    if k > 1:
                        self.assertEqual(sum(width + left + right for width, left, right in row), shelf.column, (shelf.name, count))
                        self.assertEqual((row[0][1], row[-1][2]), (shelf.edge, shelf.edge))
                    self.assertTrue(all(w <= shelf.widest for w, _, _ in row), (shelf.name, count))
                    at += k

    def test_a_long_handle_is_shortened_not_spilled(self):
        shelf = tags.SHELVES["wide"]
        width, left, right = tags.plan(3, shelf)[0]
        kit = Kit(build.load_config(), tags.layout(shelf, width, left, right))
        link = links.resolve({"url": "https://example.com/a/very/long/path/that/will/never/fit/on/a/tag"})
        markup, _ = tags.tag(kit, link, shelf, width)
        self.assertIn("…</span>", markup)

    def test_works_follow_pin_hide_and_max(self):
        repos = [dict(REPO, owner="yohaki-ofi", name=n, stars=s) for n, s in (("a", 5), ("b", 9), ("c", 1), ("yohaki-ofi", 50))]
        names = [r["name"] for r in works.pick(repos, "yohaki-ofi", {"pin": ["c"], "hide": ["a"], "max": 2})]
        self.assertEqual(names, ["c", "b"])

    def test_works_and_languages_join_the_logbook(self):
        config = build.load_config()
        repos = [REPO, dict(REPO, name="quiet", owner="yohaki-ofi", description="", stars=0, language="Slint")]
        files = build.render_all(config, TODAY, stats("2026-11-28", repos=repos,
                                                      languages={"Rust": 900, "Slint": 300, "Python": 5}))
        self.assertFalse([name for name in files if "work-" in name])
        for size in ("wide", "mid", "narrow"):
            svg = files[f"assets/log-{size}.svg"]
            self.assertIn("yhk-studio", svg)
            self.assertIn("quiet", svg)  # a repository without a description still has a row
            self.assertIn("Languages", svg)
            self.assertIn("Rust<em>75%", svg)
            self.assertIn("Slint<em>25%", svg)
            self.assertNotIn("Python<em>", svg)  # a crumb of a language is left out
        self.assertIn("9 days ago", files["assets/log-wide.svg"])
        self.assertIn("Work: yhk-studio, quiet.", files["README.md"])
        self.assertIn("Languages: Rust 75%, Slint 25%.", files["README.md"])

    def test_sections_follow_the_config(self):
        config = dict(build.load_config(), sections=["postcard", "ticket"])
        readme = build.render_all(config, TODAY)["README.md"]
        self.assertLess(readme.index("postcard-wide"), readme.index("ticket-wide"))
        self.assertNotIn("tag-", readme)
        self.assertNotIn("log-", readme)

    def test_pieces_that_left_are_removed(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "assets").mkdir()
            (out / "assets/tag-myspace-wide.svg").write_text("old")
            (out / "assets/work-old-repo.svg").write_text("old")
            (out / "assets/avatar.svg").write_text("mine")
            build.main(["--out", tmp, "--date", "2026-11-29"])
            self.assertFalse((out / "assets/tag-myspace-wide.svg").exists())
            self.assertFalse((out / "assets/work-old-repo.svg").exists())
            self.assertTrue((out / "assets/avatar.svg").exists())
            readme = (Path(tmp) / "README.md").read_text(encoding="utf-8")
            self.assertIn('srcset="assets/ticket-narrow.svg"', readme)
            self.assertIn('src="assets/tag-ko-fi-wide.svg"', readme)
            self.assertNotIn("raw.githubusercontent.com", readme)
            self.assertEqual(build.main(["--out", tmp, "--date", "2026-11-29", "--check"]), 0)

    def test_an_old_postcard_is_noted(self):
        config = build.load_config()
        written = config["postcard"]["written"]
        self.assertEqual(build.notes(config, written), [])
        self.assertTrue(build.notes(config, date.fromordinal(written.toordinal() + 90)))

    def test_cyrillic_words_build(self):
        config = build.load_config()
        config = dict(config, postcard=dict(config["postcard"], lines=[{"label": "Сейчас", "text": "Мастерская."}]))
        self.assertIn("Мастерская", build.render_all(config, TODAY)["assets/postcard-wide.svg"])


class Type(unittest.TestCase):
    def test_missing_glyph_is_reported(self):
        with self.assertRaises(MissingGlyph):
            Face(ROOT / "fonts/geist.ttf").check("漢")

    def test_stack_falls_back_to_the_next_face(self):
        stack = Stack(Face(ROOT / "fonts/geist.ttf", 500), Face(ROOT / "fonts/yuji.ttf"))
        self.assertGreater(stack.width("よはく", 20), 45)

    def test_lines_do_not_end_on_short_words(self):
        face = Face(ROOT / "fonts/geist.ttf", 400)
        text = build.load_config()["identity"]["role"]
        for size, measure in ((16, 300), (14.5, 220), (14, 180)):
            for line in wrap(face, text, size, measure)[:-1]:
                self.assertNotIn(line.split()[-1].lower(), SHORT_WORDS, (size, measure, line))


if __name__ == "__main__":
    unittest.main()
