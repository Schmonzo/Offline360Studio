import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ViewerLifecycleTests(unittest.TestCase):
    def test_viewer_owns_scene_cleanup(self):
        source = (ROOT / "static/js/viewer.js").read_text(encoding="utf-8")
        cleanup = source.split("function destroyCurrentScene() {", 1)[1].split("function openInfoDialog(", 1)[0]
        self.assertIn("panoramaViewer.destroy()", cleanup)
        self.assertNotIn("currentScene.destroy()", cleanup)
        self.assertLess(cleanup.index("panoramaViewer.destroy()"), cleanup.index("panoramaViewer = null"))
        self.assertLess(cleanup.index("panoramaViewer.destroy()"), cleanup.index("el.replaceChildren()"))
        self.assertIn("currentScene.switchTo({ transitionDuration: 0 })", source)
