#!/usr/bin/env python3
"""Functional CLI check for the mDNS registration helper.

The real helper talks to systemd-resolved over the system D-Bus.  This test
runs the production CLI in a subprocess with a private fake ``dbus`` module so
it verifies argument handling, service-name/path construction and the
register/unregister flow without touching the host bus.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "meross_local_broker/rootfs/opt/custom_broker/mdns_register.py"

FAKE_DBUS = textwrap.dedent(
    """
    import json
    import os

    class DBusException(Exception):
        def __init__(self, name="org.freedesktop.DBus.Error.Failed"):
            super().__init__(name)
            self.name = name

        def get_dbus_name(self):
            return self.name

    class _Manager:
        def RegisterService(self, service_name, template, service_type,
                            port, priority, weight, txt):
            data = {
                "service_name": service_name,
                "template": template,
                "service_type": service_type,
                "port": port,
                "priority": priority,
                "weight": weight,
                "txt": [{key: bytes(value).decode("utf-8")}
                        for entry in txt for key, value in entry.items()],
            }
            with open(os.environ["MDNS_TEST_STATE"], "w", encoding="utf-8") as handle:
                json.dump({"registered": data}, handle)
            return f"/org/freedesktop/resolve1/dnssd/{service_name}"

        def UnregisterService(self, path):
            with open(os.environ["MDNS_TEST_STATE"], encoding="utf-8") as handle:
                state = json.load(handle)
            state.setdefault("unregistered", []).append(path)
            with open(os.environ["MDNS_TEST_STATE"], "w", encoding="utf-8") as handle:
                json.dump(state, handle)

    class _Bus:
        def get_object(self, service, path):
            return object()

    def SystemBus():
        return _Bus()

    def Interface(resolved, dbus_interface=None):
        return _Manager()
    """
)


class MdnsCliTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "dbus.py").write_text(FAKE_DBUS, encoding="utf-8")
        self.state = self.root / "state.json"
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(self.root)
        self.env["MDNS_TEST_STATE"] = str(self.state)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            check=True, text=True, capture_output=True, env=self.env,
            cwd=self.root)

    def test_register_cli_builds_service_and_txt_records(self):
        result = self.run_cli(
            "register", "meross_local_api", "meross_local_api",
            "_meross-api._tcp", "2004", "--update-if-present",
            "--set", "host=192.0.2.10", "https_port=2004")
        self.assertIn("Requested service registration for 'meross_local_api'",
                      result.stdout)
        self.assertIn("Registered to /org/freedesktop/resolve1/dnssd/meross_local_api",
                      result.stdout)
        state = json.loads(self.state.read_text(encoding="utf-8"))
        self.assertEqual(state["registered"]["service_name"], "meross_local_api")
        self.assertEqual(state["registered"]["service_type"], "_meross-api._tcp")
        self.assertEqual(state["registered"]["port"], 2004)
        self.assertEqual(state["registered"]["txt"], [
            {"host": "192.0.2.10"}, {"https_port": "2004"}])

    def test_unregister_cli_uses_service_path(self):
        self.run_cli(
            "register", "meross_local_mqtt", "meross_local_mqtt",
            "_meross-mqtt._tcp", "2001")
        result = self.run_cli("unregister", "meross_local_mqtt")
        self.assertIn("Requested service unregistration for 'meross_local_mqtt'",
                      result.stdout)
        state = json.loads(self.state.read_text(encoding="utf-8"))
        self.assertEqual(
            state["unregistered"],
            ["/org/freedesktop/resolve1/dnssd/meross_local_mqtt"])


if __name__ == "__main__":
    unittest.main()
