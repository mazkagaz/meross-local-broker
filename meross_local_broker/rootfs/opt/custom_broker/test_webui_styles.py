"""Static checks for the Web UI shell and tuning capture layout."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
WEB = ROOT / "meross_local_broker" / "addon_web_ui" / "src" / "app"


class WebUiStyleTest(unittest.TestCase):
    def test_header_stays_above_content(self):
        css = (WEB / "shell" / "header" / "header.component.scss").read_text()
        self.assertIn("z-index: 100;", css)

    def test_logs_flatten_empty_lines_and_hide_line_copy(self):
        source = (WEB / "logs" / "service-logs-page.component.ts").read_text()
        self.assertIn("physicalLines", source)
        self.assertNotIn("line-copy", source)
        self.assertIn("line-height: 1.35;", source)
        self.assertIn(".line-text", source)
        self.assertIn("white-space: pre;", source)
        self.assertIn("split(/\\r\\n|\\r|\\n/)", source)
        self.assertNotIn("u001b\\[[0-9;]*m", source)

    def test_capture_panel_is_sticky_below_header(self):
        css = (WEB / "tuning" / "tuning.component.scss").read_text()
        self.assertIn("position: sticky;", css)
        self.assertIn("top: 80px;", css)
        self.assertIn("overflow: visible;", css)


if __name__ == "__main__":
    unittest.main()
