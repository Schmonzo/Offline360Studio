import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app
from api_test_helpers import authorized_client


class MediaRemovalTests(unittest.TestCase):
    def test_bulk_removal_and_rescan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            media = root / "media"
            with patch.multiple(app, MEDIA_DIR=media, PHOTO_DIR=media / "photos",
                                VIDEO_DIR=media / "videos", THUMB_DIR=media / "thumbs",
                                DATA_DIR=root / "data", CONFIG_DIR=root / "data/config",
                                MAPS_DIR=root / "data/maps", DB_PATH=root / "data/test.db",
                                LOG_PATH=root / "logs/test.log"):
                app.init_db()
                paths = [media / "videos" / name for name in ("a.mp4", "b.mp4", "c.mp4")]
                for path in paths:
                    path.write_bytes(b"test")
                app.scan_media()
                items = app.media_rows()
                ids = [row["id"] for row in items[:2]]
                client = authorized_client(app.app)
                self.assertEqual(client.post("/api/media/delete", json={"media_ids": [ids[0], 999999]}).status_code, 404)
                self.assertTrue(all(path.exists() for path in paths))
                self.assertEqual(app.app.test_client().post("/api/media/delete", json={"media_ids": ids}).status_code, 403)
                response = client.post("/api/media/delete", json={"media_ids": ids})
                self.assertEqual(response.status_code, 200, response.get_json())
                self.assertEqual(response.get_json()["deleted"], 2)
                app.scan_media()
                self.assertEqual(len(app.media_rows()), 1)
                self.assertEqual(len(list((media / ".removed").rglob("*.mp4"))), 2)
                self.assertTrue(paths[2].exists())
                removed = next((media / ".removed").rglob("*.mp4"))
                self.assertEqual(client.get("/media/" + removed.relative_to(media).as_posix()).status_code, 404)

    def test_invalid_ids(self):
        client = authorized_client(app.app)
        for ids in ([], [True], [1, 1], ["1"], [-1]):
            self.assertEqual(client.post("/api/media/delete", json={"media_ids": ids}).status_code, 400)
