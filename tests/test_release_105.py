import unittest
from api_test_helpers import authorized_client
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import app
from core import backup


class Release105Tests(unittest.TestCase):
    def test_token_required_and_not_cached(self):
        raw = app.app.test_client()
        self.assertEqual(raw.post("/api/rescan").status_code, 403)
        self.assertEqual(raw.post("/api/rescan", headers={"X-Offline360-Token": "wrong"}).status_code, 403)
        session = raw.get("/api/session")
        self.assertEqual(session.status_code, 200)
        self.assertEqual(session.headers["Cache-Control"], "no-store")
        self.assertEqual(raw.get("/api/session", headers={"Origin": "https://foreign.example"}).status_code, 403)
        self.assertEqual(raw.post("/api/rescan", headers={
            "X-Offline360-Token": session.get_json()["token"],
            "Sec-Fetch-Site": "cross-site",
        }).status_code, 403)

    def test_endpoint_limits(self):
        client = authorized_client(app.app)
        limits = {
            "/api/gpx/import": app.gpx.MAX_GPX_FILE_SIZE + app.MULTIPART_OVERHEAD,
            "/api/maps/sources/import": app.mbtiles.MAX_MBTILES_SIZE + app.MULTIPART_OVERHEAD,
            "/api/backup/import": app.backup.MAX_BACKUP_SIZE + app.MULTIPART_OVERHEAD,
            "/api/projects": 1024 * 1024,
        }
        for endpoint, limit in limits.items():
            with self.subTest(endpoint=endpoint):
                response = client.post(endpoint, environ_overrides={"CONTENT_LENGTH": str(limit + 1)})
                self.assertEqual(response.status_code, 413)

    def test_foreign_origin_rejected(self):
        client = authorized_client(app.app)
        self.assertEqual(client.post("/api/rescan", headers={"Origin": "https://example.org"}).status_code, 403)
        self.assertEqual(client.get("/api/version", headers={"Host": "example.org"}).status_code, 400)

    def test_invalid_media_payload(self):
        client = authorized_client(app.app)
        self.assertEqual(client.patch("/api/media/1", json={"favorite": "invalid"}).status_code, 400)
        self.assertEqual(client.patch("/api/media/1", json=["title"]).status_code, 400)

    def test_thumbnail_names_unique(self):
        from PIL import Image
        with TemporaryDirectory() as root:
            base = Path(root)
            thumbs = base / "thumbs"
            thumbs.mkdir()
            for name in ("a", "b"):
                (base / name).mkdir()
                Image.new("RGB", (20, 20)).save(base / name / "same.jpg")
            with patch.object(app, "THUMB_DIR", thumbs), patch.object(app, "rel", side_effect=lambda p: p.relative_to(base).as_posix()):
                first = app.create_photo_thumbnail(base / "a" / "same.jpg")
                second = app.create_photo_thumbnail(base / "b" / "same.jpg")
            self.assertIsNotNone(first)
            self.assertIsNotNone(second)
            self.assertNotEqual(first, second)

    def test_rollback_on_target_volume(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            old = base / "data.db"
            new = base / "new.db"
            old.write_text("old")
            new.write_text("new")
            target, saved = backup._swap_path(new, old, Path("token"))
            self.assertEqual(saved.parent, old.parent)
            self.assertEqual(saved.read_text(), "old")
            self.assertEqual(target.read_text(), "new")
