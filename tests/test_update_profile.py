import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts import update_profile as profile

ROOT = Path(profile.ROOT)


class ProfileTests(unittest.TestCase):
    def test_artwork_is_valid_and_up_to_date(self):
        for name, content in profile.static_assets().items():
            ET.fromstring(content)
            self.assertEqual((ROOT / "assets" / name).read_text(encoding="utf-8"), content, name)

    def test_every_picture_in_the_readme_exists(self):
        import re
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        pictures = re.findall(r'(?:src|srcset)="(assets/[^"]+)"', readme)
        self.assertGreater(len(pictures), 8)
        for picture in pictures:
            self.assertTrue((ROOT / picture).is_file(), picture)


if __name__ == "__main__":
    unittest.main()
