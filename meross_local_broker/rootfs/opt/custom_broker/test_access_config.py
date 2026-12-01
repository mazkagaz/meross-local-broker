# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Static checks for the broker's administrative exposure."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
ADDON = ROOT / "meross_local_broker"


class AccessConfigTest(unittest.TestCase):
    def test_panel_admin_is_explicit(self):
        config = (ADDON / "config.yaml").read_text()
        self.assertIn("\npanel_admin: true\n", config)

    def test_https_ui_is_restricted_to_ingress_cidr(self):
        nginx = (ADDON / "rootfs" / "etc" / "nginx" / "ingress.conf").read_text()
        https_server = nginx.split("listen 2004 ssl", 1)[1]
        root_location = https_server.split("location / {", 1)[1].split("}", 1)[0]
        self.assertIn("allow %%whitelisted_inbound_cidr%%;", root_location)
        self.assertIn("deny all;", root_location)


if __name__ == "__main__":
    unittest.main()
