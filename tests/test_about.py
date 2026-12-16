import unittest
from pathlib import Path

import app as panorama_app
from api_test_helpers import authorized_client

ROOT = Path(__file__).resolve().parents[1]


class AboutTests(unittest.TestCase):
    def test_local_documents_match_source(self):
        client = authorized_client(panorama_app.app)
        for slug, filename in (
            ("license", "LICENSE"),
            ("changelog", "CHANGELOG.md"),
            ("third-party", "THIRD_PARTY_NOTICES.md"),
        ):
            with self.subTest(slug=slug):
                response = client.get("/about/" + slug)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.mimetype, "text/plain")
                self.assertEqual(response.data, (ROOT / filename).read_bytes())
                response.close()

    def test_about_does_not_expose_other_files(self):
        client = authorized_client(panorama_app.app)
        for slug in ("app.py", "requirements.txt", "unknown", "../app.py"):
            with self.subTest(slug=slug):
                self.assertEqual(client.get("/about/" + slug).status_code, 404)

    def test_dialog_uses_central_version_and_local_documents(self):
        page = (ROOT / "static/index.html").read_text(encoding="utf-8")
        script = (ROOT / "static/js/app.js").read_text(encoding="utf-8")
        self.assertIn('id="aboutDialog"', page)
        self.assertIn('id="aboutOpenBtn"', page)
        self.assertIn('id="aboutAppVersion"', page)
        self.assertIn('method="dialog"', page)
        self.assertIn("aboutVersionElement.textContent", script)
        self.assertIn("dialog.showModal()", script)
        for slug in ("license", "changelog", "third-party"):
            self.assertIn(f'href="/about/{slug}"', page)
