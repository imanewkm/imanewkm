import io
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from scripts import update_projects as projects

def repo(name, **kwargs):
    return {"name": name, "private": False, "fork": False, "archived": False, **kwargs}

class RecentProjectsTests(unittest.TestCase):
    def test_only_three_eligible_public_repositories_in_push_order(self):
        data = [repo("secret", private=True), repo("fork", fork=True), repo("archive", archived=True),
                repo("imanewkm"), repo("newest"), repo("second"), repo("third"), repo("fourth")]
        with patch.object(projects.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
            self.assertEqual([r["name"] for r in projects.fetch_projects()], ["newest", "second", "third"])

    def test_pagination_does_not_stop_at_excluded_repositories(self):
        pages = [io.BytesIO(json.dumps([repo("fork", fork=True)] * 100).encode()),
                 io.BytesIO(json.dumps([repo("public")]).encode())]
        with patch.object(projects.urllib.request, "urlopen", side_effect=pages):
            self.assertEqual([r["name"] for r in projects.fetch_projects()], ["public"])

    def test_card_is_valid_svg_and_escapes_untrusted_metadata(self):
        card = projects.card_svg(repo('a"b', description='<script>alert("x")</script>', language="C & C++"), 1)
        ET.fromstring(card)
        self.assertNotIn("<script>", card)
        self.assertIn("&lt;script&gt;", card)
        self.assertIn("C &amp; C++", card)
        self.assertNotIn("LANG", card)

    def test_missing_metadata_omits_description_and_language_band(self):
        card = projects.card_svg(repo("plain"), 2)
        ET.fromstring(card)
        self.assertNotIn('y="160"', card)

    def test_cards_carry_intrinsic_size_and_a_fixed_display_width(self):
        root = ET.fromstring(projects.card_svg(repo("plain"), 1))
        self.assertEqual((root.get("width"), root.get("height")), ("286", "204"))
        rendered = projects.render_projects([repo("plain")])
        self.assertIn(f'width="{projects.DISPLAY_WIDTH}"', rendered)
        self.assertNotIn("%", rendered)
        self.assertLess(projects.DISPLAY_WIDTH * 3, 846)

    def test_long_text_stays_inside_the_card(self):
        card = projects.card_svg(repo("a" * 40, description="word " * 60, language="VeryLongLanguageName"), 3)
        ET.fromstring(card)
        groups = list(__import__("re").finditer(
            r'<g fill="[^"]+" transform="translate\(([\d.]+) [\d.]+\) scale\(([\d.]+) -', card))
        self.assertEqual(len(groups), 1 + 2 + 2 + 1)  # header, title, description, language
        self.assertTrue(all(float(g[1]) >= 0 and float(g[2]) > 0 for g in groups))

    def test_title_size_shrinks_for_long_repository_names(self):
        limit = projects.CARD_WIDTH - 32
        short = projects.fitted_title("Nafas", limit)
        long = projects.fitted_title("Consultation_landing_page", limit)
        self.assertEqual(short, ("Nafas", 16))
        self.assertEqual(long, ("Consultation landing page", 16))
        self.assertNotIn("_", long[0])
        tiny = projects.fitted_title("a" * 80, limit)
        self.assertLess(tiny[1], 16)
        self.assertLessEqual(projects.text_width(tiny[0], tiny[1]), limit * projects.TITLE_LINES)

    def test_wrap_truncates_past_the_requested_line_count(self):
        rows = projects.wrap("alpha beta gamma delta epsilon", 10.5, projects.text_width("alpha beta", 10.5), 2)
        self.assertLessEqual(len(rows), 2)
        self.assertTrue(rows[-1].endswith("..."))

    def test_refresh_replaces_only_project_block_and_failure_preserves_readme(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "README.md"
            original = "before\n" + projects.START + "\nold\n" + projects.END + "\nafter"
            target.write_text(original, encoding="utf-8")
            with patch.object(projects, "ROOT", root), patch.object(projects, "fetch_projects", side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    projects.main()
            self.assertEqual(target.read_text(encoding="utf-8"), original)
            self.assertFalse((root / projects.CARD_DIR).exists())
            with patch.object(projects, "ROOT", root), patch.object(projects, "fetch_projects", return_value=[repo("new")]):
                projects.main()
            updated = target.read_text(encoding="utf-8")
            self.assertTrue(updated.startswith("before\n" + projects.START))
            self.assertTrue(updated.endswith(projects.END + "\nafter"))
            self.assertIn('src="assets/projects/new.svg"', updated)
            self.assertTrue((root / projects.CARD_DIR / "new.svg").is_file())
            self.assertNotIn("\nold\n", updated)

    def test_refresh_removes_cards_for_projects_no_longer_listed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / projects.CARD_DIR).mkdir(parents=True)
            (root / projects.CARD_DIR / "old.svg").write_text("<svg/>", encoding="utf-8")
            (root / "README.md").write_text(projects.START + "\n" + projects.END, encoding="utf-8")
            with patch.object(projects, "ROOT", root), patch.object(projects, "fetch_projects", return_value=[repo("new")]):
                projects.main()
            self.assertFalse((root / projects.CARD_DIR / "old.svg").exists())
            self.assertTrue((root / projects.CARD_DIR / "new.svg").is_file())

if __name__ == "__main__":
    unittest.main()
