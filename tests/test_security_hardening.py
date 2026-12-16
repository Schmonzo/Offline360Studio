import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
from core import gpx


class SecurityHardeningTests(unittest.TestCase):
    def test_encoded_xml_declarations_rejected(self):
        xml = '<!DOCTYPE gpx [<!ENTITY x "test">]><gpx>&x;</gpx>'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.gpx"
            for encoding in ("utf-8", "utf-16", "utf-16-be", "utf-32"):
                with self.subTest(encoding=encoding):
                    path.write_bytes(xml.encode(encoding))
                    with self.assertRaises(gpx.GpxError) as caught:
                        gpx.parse_gpx(path)
                    self.assertEqual(caught.exception.code, "unsafe_xml")

    def test_media_rejects_active_content_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "media"
            root.mkdir()
            (root / "page.html").write_text("<html>test</html>")
            (root / "photo.jpg").write_bytes(b"test")
            (root.parent / "secret.jpg").write_bytes(b"secret")
            with patch.object(app, "MEDIA_DIR", root):
                client = app.app.test_client()
                for path in ("/media/page.html", "/media/../secret.jpg", "/media/missing.jpg"):
                    self.assertEqual(client.get(path).status_code, 404)
                response = client.get("/media/photo.jpg")
                self.assertEqual(response.status_code, 200)
                response.close()
