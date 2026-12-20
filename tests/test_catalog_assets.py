"""Regression checks for the local marketplace catalogue and image routing."""
import hashlib
import json
import re
import unittest
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


class CatalogAssetsTest(unittest.TestCase):
    def test_accessory_photos_are_present_distinct_and_decodable(self):
        catalogue = json.loads((ROOT / 'acc_db.js').read_text(encoding='utf-8').split('=', 1)[1].strip().rstrip(';'))
        paths = set()
        hashes = set()
        for item in catalogue:
            with self.subTest(item=item['n']):
                path = item['img']
                self.assertTrue(path.startswith('/accessories/' + item['c'] + '/'))
                self.assertNotIn(path, paths)
                paths.add(path)
                file = ROOT / path.lstrip('/')
                data = file.read_bytes()
                digest = hashlib.sha256(data).digest()
                self.assertNotIn(digest, hashes)
                hashes.add(digest)
                with Image.open(file) as image:
                    image.verify()

    def test_business_vehicle_and_case_image_references_exist(self):
        for name in ('car_img.js', 'biz_db.js', 'biz_full.js'):
            data = (ROOT / name).read_text(encoding='utf-8')
            paths = set(re.findall(r'/carimg/[^"\s,]+', data))
            self.assertTrue(paths)
            for path in paths:
                with self.subTest(source=name, path=path):
                    self.assertTrue((ROOT / path.lstrip('/')).is_file())


if __name__ == '__main__':
    unittest.main()
