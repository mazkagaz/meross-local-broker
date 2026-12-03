# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-12).
"""Unit tests for the mDNS D-Bus registration helper."""
import contextlib
import io
import sys
import types
import unittest
from argparse import Namespace
from unittest.mock import patch

# dbus-python is a container dependency; provide a stub so the module can be
# imported on development hosts and in the unit-test runner.
if "dbus" not in sys.modules:
    try:
        import dbus  # noqa: F401
    except ModuleNotFoundError:
        fake_dbus = types.ModuleType("dbus")
        fake_dbus.SystemBus = lambda: None
        fake_dbus.Interface = lambda *args, **kwargs: None

        class _StubDBusException(Exception):
            def get_dbus_name(self):
                return "org.freedesktop.DBus.Error.Failed"

        fake_dbus.DBusException = _StubDBusException
        sys.modules["dbus"] = fake_dbus

import mdns_register


class FakeDBusException(Exception):
    def __init__(self, name):
        super().__init__(name)
        self._name = name

    def get_dbus_name(self):
        return self._name


class FakeManager:
    def __init__(self):
        self.registered = []
        self.unregistered = []
        self.fail_next = None

    def RegisterService(self, *args):
        self.registered.append(args)
        if self.fail_next is not None:
            name, self.fail_next = self.fail_next, None
            raise FakeDBusException(name)
        return f"/org/freedesktop/resolve1/dnssd/{args[0]}"

    def UnregisterService(self, path):
        self.unregistered.append(path)


class FakeResolved:
    pass


class FakeBus:
    def __init__(self, manager):
        self.manager = manager
        self.objects = []

    def get_object(self, service, path):
        self.objects.append((service, path))
        return FakeResolved()


class MdnsRegisterTest(unittest.TestCase):
    def setUp(self):
        self.manager = FakeManager()
        self.bus = FakeBus(self.manager)
        self.patchers = [
            patch.object(mdns_register, "SystemBus", return_value=self.bus),
            patch.object(mdns_register, "Interface",
                         return_value=self.manager),
            patch.object(mdns_register, "DBusException", FakeDBusException),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_parse_register_arguments(self):
        argv = [
            "mdns_register.py", "register", "svc", "svc-template",
            "_meross._tcp", "2004", "--priority", "3", "--weight", "7",
            "--set", "host=192.0.2.10", "https_port=2004",
        ]
        with patch.object(sys, "argv", argv):
            args = mdns_register._parse_args()
        self.assertEqual(args.command, "register")
        self.assertEqual(args.service_port, 2004)
        self.assertEqual(args.priority, 3)
        self.assertEqual(args.weight, 7)
        self.assertEqual(args.set, ["host=192.0.2.10", "https_port=2004"])

    def test_register_service_converts_txt_records(self):
        path = mdns_register._register_service(
            "svc", "svc-template", "_meross._tcp", 2004, 1, 1,
            ["host=192.0.2.10", "https_port=2004"])
        self.assertEqual(path, "/org/freedesktop/resolve1/dnssd/svc")
        self.assertEqual(
            self.manager.registered[0][6],
            [{"host": bytearray(b"192.0.2.10")},
             {"https_port": bytearray(b"2004")}])
        self.assertEqual(self.bus.objects,
                         [("org.freedesktop.resolve1",
                           "/org/freedesktop/resolve1")])

    def test_register_service_without_txt_records(self):
        mdns_register._register_service(
            "svc", "svc-template", "_meross._tcp", 2001, 1, 1, None)
        self.assertEqual(self.manager.registered[0][6], [])

    def test_existing_service_without_update_is_raised(self):
        self.manager.fail_next = "org.freedesktop.resolve1.DnssdServiceExists"
        with self.assertRaises(FakeDBusException):
            mdns_register.register_service(
                "svc", "svc-template", "_meross._tcp", 2004, 1, 1, [],
                update_if_present=False)
        self.assertEqual(len(self.manager.registered), 1)
        self.assertEqual(self.manager.unregistered, [])

    def test_existing_service_is_replaced_when_requested(self):
        self.manager.fail_next = "org.freedesktop.resolve1.DnssdServiceExists"
        path = mdns_register.register_service(
            "svc", "svc-template", "_meross._tcp", 2004, 1, 1, [],
            update_if_present=True)
        self.assertEqual(path, "/org/freedesktop/resolve1/dnssd/svc")
        self.assertEqual(
            self.manager.unregistered,
            ["/org/freedesktop/resolve1/dnssd/svc"])
        self.assertEqual(len(self.manager.registered), 2)

    def test_unrelated_dbus_error_is_propagated(self):
        self.manager.fail_next = "org.freedesktop.DBus.Error.AccessDenied"
        with self.assertRaises(FakeDBusException):
            mdns_register.register_service(
                "svc", "svc-template", "_meross._tcp", 2004, 1, 1, [],
                update_if_present=True)

    def test_non_dbus_error_is_propagated(self):
        with patch.object(self.manager, "RegisterService",
                          side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                mdns_register.register_service(
                    "svc", "svc-template", "_meross._tcp", 2004, 1, 1, [],
                    update_if_present=True)

    def test_unregister_service_builds_expected_path(self):
        mdns_register.unregister_service("svc")
        self.assertEqual(
            self.manager.unregistered,
            ["/org/freedesktop/resolve1/dnssd/svc"])

    def test_main_register(self):
        args = Namespace(command="register", service_name="svc",
                         service_name_template="svc-template",
                         service_type="_meross._tcp", service_port=2004,
                         priority=1, weight=1, set=None,
                         update_if_present=False)
        output = io.StringIO()
        with patch.object(mdns_register, "_parse_args", return_value=args), \
                patch.object(mdns_register, "register_service",
                             return_value="/path") as register, \
                contextlib.redirect_stdout(output):
            self.assertEqual(mdns_register.main(), 0)
        self.assertEqual(register.call_count, 1)
        self.assertIn("Requested service registration for 'svc'", output.getvalue())
        self.assertIn("Registered to /path", output.getvalue())

    def test_main_unregister(self):
        args = Namespace(command="unregister", service_name="svc")
        output = io.StringIO()
        with patch.object(mdns_register, "_parse_args", return_value=args), \
                patch.object(mdns_register, "unregister_service") as unregister, \
                contextlib.redirect_stdout(output):
            self.assertEqual(mdns_register.main(), 0)
        unregister.assert_called_once_with("svc")
        self.assertIn("Requested service unregistration for 'svc'",
                      output.getvalue())

    def test_main_without_command_is_invalid(self):
        args = Namespace(command=None)
        with patch.object(mdns_register, "_parse_args", return_value=args):
            with self.assertRaises(ValueError):
                mdns_register.main()


if __name__ == "__main__":
    unittest.main()
