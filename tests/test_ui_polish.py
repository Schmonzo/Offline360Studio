import unittest
from pathlib import Path
import app

ROOT = Path(__file__).resolve().parents[1]


class UiPolishTests(unittest.TestCase):
    def test_favicon_is_local(self):
        client = app.app.test_client()
        for url in ("/favicon.ico", "/static/favicon.svg"):
            response = client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.mimetype, "image/svg+xml")
            response.close()

    def test_dynamic_controls_have_names(self):
        for filename, marker in (
            ("map.js", "checkbox.name"),
            ("offline_maps.js", "input.name"),
            ("video360.js", "this.timeline.name"),
            ("video360.js", "this.volume.name"),
        ):
            self.assertIn(marker, (ROOT / "static/js" / filename).read_text(encoding="utf-8"))
