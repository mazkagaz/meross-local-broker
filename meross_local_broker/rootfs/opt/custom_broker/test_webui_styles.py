"""Intentional source-contract checks for the Web UI shell and layout.

These are T-B6 change detectors, not behavioural tests: the Angular unit
environment cannot reliably assert computed layout or Android WebView download
timing. Keep them centralized here and update the expected source markers when
the UI is intentionally changed.
"""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
WEB = ROOT / "meross_local_broker" / "addon_web_ui" / "src" / "app"


class WebUiStyleTest(unittest.TestCase):
    def test_header_stays_above_content(self):
        # T-B6: source contract, intentionally coupled to the shell layout.
        css = (WEB / "shell" / "header" / "header.component.scss").read_text()
        self.assertIn("z-index: 100;", css)

    def test_logs_ignore_template_whitespace(self):
        # T-B6: source contract for the WebView log renderer.
        source = (WEB / "logs" / "service-logs-page.component.ts").read_text()
        self.assertIn('[textContent]="segment.text"', source)
        self.assertIn('<mat-icon>file_download</mat-icon>', source)
        self.assertIn('class="redacted-icon"', source)
        self.assertIn('viewBox="0 -960 960 960"', source)
        self.assertNotIn('<mat-icon>masks</mat-icon>', source)
        self.assertIn('downloadRedactedLogs', source)
        self.assertIn(".line-text > span", source)
        self.assertIn("white-space: normal;", source)
        self.assertNotIn("physicalLines", source)
        self.assertNotIn("line-copy", source)

    def test_redacted_download_uses_server_flag(self):
        # T-B6: source contract for the admin API query flag.
        source = (WEB / "services" / "admin.ts").read_text()
        self.assertIn("redacted=1", source)

    def test_downloads_keep_blob_urls_alive_for_android_webview(self):
        # T-B6: source contract for the Android WebView blob lifetime.
        source = (WEB / "util" / "download.ts").read_text()
        self.assertIn("BLOB_REVOKE_DELAY_MS = 10_000", source)
        self.assertIn("document.body.appendChild(anchor)", source)
        self.assertIn("anchor.remove()", source)
        self.assertIn("setTimeout(", source)

    def test_agent_rotation_lives_in_configuration(self):
        # UI-1: the maintenance control belongs to the configuration page.
        home_html = (WEB / "home" / "home.component.html").read_text()
        home_ts = (WEB / "home" / "home.component.ts").read_text()
        account_html = (
            WEB / "configuration" / "account.component.html").read_text()
        self.assertNotIn("Rotate Local Agent secret", home_html)
        self.assertNotIn("rotateAgentSecret", home_ts)
        setup_html = (WEB / "setup" / "setup.component.html").read_text()
        self.assertIn("Rotate Local Agent secret", account_html)
        self.assertIn("rotateAgentSecret", account_html)
        self.assertIn("[showAgentMaintenance]=\"true\"", setup_html)

    def test_capture_panel_is_sticky_below_header(self):
        # T-B6: source contract for the tuning panel layout.
        css = (WEB / "tuning" / "tuning.component.scss").read_text()
        self.assertIn("position: sticky;", css)
        self.assertIn("top: 80px;", css)
        self.assertIn("overflow: visible;", css)


if __name__ == "__main__":
    unittest.main()
