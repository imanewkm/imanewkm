import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from scripts import update_profile as profile


def stats_xml(value="0"):
    return '<svg>' + ''.join(f'<text data-testid="{key}">{value}</text>' for key in profile.STAT_LABELS) + '</svg>'


def language_xml(entries):
    return '<svg>' + ''.join(f'<text data-testid="lang-name">{name} {percent}%</text>' for name, percent in entries) + '</svg>'


class AnalyticsTests(unittest.TestCase):
    def test_zero_and_abbreviated_counts_reach_accessible_card(self):
        for value in ["0", "1.2k", "42"]:
            with self.subTest(value=value):
                stats, languages = profile.parse_sources(stats_xml(value), language_xml([("Python", "100")]))
                rendered = profile.analytics_assets(stats, languages, "2026-12-13 06:23 UTC")
                root = ET.fromstring(rendered["github-stats.svg"])
                description = root.find('{http://www.w3.org/2000/svg}desc').text
                self.assertIn("Stars: " + value, description)
                self.assertIn("Commits / last year: " + value, description)
                self.assertEqual(len(root.findall('.//{http://www.w3.org/2000/svg}rect')), 1)

    def test_language_share_sets_visible_bar_and_accessible_value(self):
        stats, languages = profile.parse_sources(stats_xml(), language_xml([("Python", "75"), ("C++", "25")]))
        root = ET.fromstring(profile.analytics_assets(stats, languages, "2026-12-13 06:23 UTC")["top-languages.svg"])
        bars = [node for node in root.iter() if node.tag.endswith('rect') and node.get('fill') in profile.COLORS]
        self.assertEqual([node.get('width') for node in bars], ["300", "100"])
        self.assertIn("C++: 25.00%", root.find('{http://www.w3.org/2000/svg}desc').text)

    def test_bad_sources_do_not_replace_last_successful_snapshot(self):
        invalid_pairs = [
            ("not XML", language_xml([("Python", "100")])),
            ("<svg/>", language_xml([("Python", "100")])),
            (stats_xml("invalid"), language_xml([("Python", "100")])),
            (stats_xml(), "<svg/>"),
            (stats_xml(), language_xml([("Python", "101")])),
            (stats_xml(), language_xml([("Python", "50")])),
        ]
        for pair in invalid_pairs:
            with self.subTest(pair=pair), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "assets").mkdir()
                target = root / "assets/github-stats.svg"
                target.write_text("last successful snapshot", encoding="utf-8")
                with patch.object(profile, "ROOT", root), patch.object(profile, "fetch_source", side_effect=pair):
                    with self.assertRaises((ValueError, ET.ParseError)):
                        profile.main()
                self.assertEqual(target.read_text(encoding="utf-8"), "last successful snapshot")

    def test_source_outage_does_not_replace_last_successful_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets").mkdir()
            target = root / "assets/top-languages.svg"
            target.write_text("previous languages", encoding="utf-8")
            with patch.object(profile, "ROOT", root), patch.object(profile, "fetch_source", side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    profile.main()
            self.assertEqual(target.read_text(encoding="utf-8"), "previous languages")

    def test_refresh_replaces_existing_card_with_new_values(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets").mkdir()
            with patch.object(profile, "ROOT", root):
                for value in ["1", "2"]:
                    with patch.object(profile, "fetch_source", side_effect=[stats_xml(value), language_xml([("Python", "100")])]):
                        profile.main()
                    card = ET.parse(root / "assets/github-stats.svg")
                    self.assertIn("Stars: " + value, card.find('{http://www.w3.org/2000/svg}desc').text)
                    self.assertEqual(list((root / "assets").glob('*.tmp')), [])


if __name__ == "__main__":
    unittest.main()
