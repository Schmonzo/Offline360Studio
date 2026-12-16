import unittest
from pathlib import Path

import app

ROOT = Path(__file__).resolve().parents[1]


class ContentSecurityPolicyTests(unittest.TestCase):
    def test_report_only_policy(self):
        response = app.app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        policy = response.headers["Content-Security-Policy-Report-Only"]
        for directive in (
            "script-src 'self'",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "worker-src 'self' blob:",
            "connect-src 'self' blob:",
        ):
            self.assertIn(directive, policy)
        self.assertNotIn("Content-Security-Policy", response.headers)
        response.close()

    def test_portable_startup_script_is_local_and_exported(self):
        page = (ROOT / "portable_viewer/index.html").read_text(encoding="utf-8")
        exporter = (ROOT / "core/portable_export.py").read_text(encoding="utf-8")
        self.assertNotIn("<script>", page)
        self.assertIn('src="assets/js/startup.js"', page)
        self.assertTrue((ROOT / "portable_viewer/startup.js").is_file())
        self.assertIn('viewer_dir / "startup.js", "assets/js/startup.js"', exporter)
