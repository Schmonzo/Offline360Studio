import unittest
from unittest.mock import patch
from pathlib import Path

import app

ROOT = Path(__file__).resolve().parents[1]


class ContentSecurityPolicyTests(unittest.TestCase):
    def test_enforced_policy(self):
        response = app.app.test_client().get("/")
        self.assertEqual(response.status_code, 200)
        policy = response.headers["Content-Security-Policy"]
        for directive in (
            "script-src 'self'",
            "object-src 'none'",
            "frame-ancestors 'none'",
            "worker-src 'self' blob:",
            "connect-src 'self' blob:",
        ):
            self.assertIn(directive, policy)
        self.assertNotIn("Content-Security-Policy-Report-Only", response.headers)
        response.close()

    def test_explicit_report_only_fallback(self):
        with patch.dict("os.environ", {"OFFLINE360_CSP_REPORT_ONLY": "1"}):
            response = app.app.test_client().get("/")
            self.assertIn("Content-Security-Policy-Report-Only", response.headers)
            self.assertNotIn("Content-Security-Policy", response.headers)
            response.close()

    def test_portable_startup_script_is_local_and_exported(self):
        page = (ROOT / "portable_viewer/index.html").read_text(encoding="utf-8")
        exporter = (ROOT / "core/portable_export.py").read_text(encoding="utf-8")
        self.assertNotIn("<script>", page)
        self.assertIn('src="assets/js/startup.js"', page)
        self.assertTrue((ROOT / "portable_viewer/startup.js").is_file())
        self.assertIn('viewer_dir / "startup.js", "assets/js/startup.js"', exporter)
