import io
import json
import tempfile
import unittest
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

    def test_untrusted_metadata_is_escaped_and_missing_metadata_is_omitted(self):
        rendered = projects.render_projects([repo('a"b', description='<script>alert("x")</script>', language="C & C++"), repo("plain")])
        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("C &amp; C++", rendered)
        self.assertIn('href="https://github.com/imanewkm/a%22b"', rendered)
        self.assertIn('<p><a href="https://github.com/imanewkm/plain"><strong>plain</strong></a></p>', rendered)
        self.assertIn("No recent public projects", projects.render_projects([]))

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
            with patch.object(projects, "ROOT", root), patch.object(projects, "fetch_projects", return_value=[repo("new")]):
                projects.main()
            updated = target.read_text(encoding="utf-8")
            self.assertTrue(updated.startswith("before\n" + projects.START))
            self.assertTrue(updated.endswith(projects.END + "\nafter"))
            self.assertIn("<strong>new</strong>", updated)
            self.assertNotIn("\nold\n", updated)


if __name__ == "__main__":
    unittest.main()
