# Modified or added for the MRS100 fork of ha-meross-local-broker (2026-11).
# Upstream: https://github.com/albertogeniola/ha-meross-local-broker (Apache-2.0).
"""Tests for broker log redaction.

Run with: python3 -m unittest test_log_redaction
"""

import logging
import sys
import unittest

from log_redaction import RedactionFilter, Redactor

UUID = "24042648935315700804c7ae03aa3c11"
MEROSS_UUID = "mss310test00000000000000000000h1"
MAC = "AA:BB:CC:DD:EE:FF"
IP = "192.168.1.25"
IPV6 = "fd00:1234:5678::42"


class LogRedactionTest(unittest.TestCase):
    def test_redacts_identifiers_and_secrets(self):
        redactor = Redactor(b"secret")
        text = (
            f"device {UUID} mac {MAC} ip {IP} mail user@example.com "
            f'topic /app/1-abcdef123456/subscribe '
            f'payload {{"messageId":"{UUID}","sign":"0123456789abcdef"}}')

        first = redactor.redact(text)
        self.assertEqual(first, redactor.redact(text))
        for value in (UUID, MAC, IP, "user@example.com",
                      "abcdef123456", "0123456789abcdef"):
            self.assertNotIn(value, first)
        self.assertIn("uuid-", first)
        self.assertIn("app-", first)

    def test_redacts_meross_uuid_and_user_id(self):
        redactor = Redactor(b"secret")
        text = (
            f"device {MEROSS_UUID} topic /appliance/{MEROSS_UUID}/publish "
            f"user /app/1/subscribe app /app/1-abcdef123456/subscribe")
        result = redactor.redact(text)
        self.assertNotIn(MEROSS_UUID, result)
        self.assertNotIn("/app/1/", result)
        self.assertIn("uuid-", result)
        self.assertIn("user-", result)

    def test_loopback_is_kept(self):
        redactor = Redactor(b"secret")
        self.assertIn("127.0.0.1", redactor.redact("127.0.0.1:2002"))
        self.assertNotIn("10.0.0.5", redactor.redact("host 10.0.0.5"))

    def test_redacts_ipv6_addresses(self):
        redactor = Redactor(b"secret")
        result = redactor.redact(f"host {IPV6} port 2001")
        self.assertNotIn(IPV6, result)
        self.assertIn("ip-", result)

    def test_filter_redacts_exception_tracebacks(self):
        try:
            raise ValueError(f"device {UUID} at {IP}")
        except ValueError:
            exc_info = sys.exc_info()
        record = logging.LogRecord(
            "broker_agent", logging.ERROR, __file__, 1,
            "request failed", (), exc_info)
        RedactionFilter(Redactor(b"secret")).filter(record)
        self.assertIn("Traceback", record.exc_text)
        self.assertNotIn(UUID, record.exc_text)
        self.assertNotIn(IP, record.exc_text)

    def test_filter_redacts_arguments(self):
        record = logging.LogRecord(
            "broker_agent", logging.INFO, __file__, 1,
            "device %s on %s", (UUID, IP), None)
        RedactionFilter(Redactor(b"secret")).filter(record)
        self.assertNotIn(UUID, record.msg)
        self.assertNotIn(IP, str(record.args))

    def test_source_logs_keep_identifiers_but_mask_secrets(self):
        redactor = Redactor(b"secret")
        text = (
            f"device {UUID} mac {MAC} ip {IP} mail user@example.com "
            f"topic /app/1-abcdef123456/subscribe "
            f'payload {{"messageId":"{UUID}","sign":"0123456789abcdef"}}')
        result = redactor.redact(text, identifiers=False)
        self.assertIn(UUID, result)
        self.assertIn(MAC, result)
        self.assertIn(IP, result)
        self.assertIn("user@example.com", result)
        self.assertIn("/app/1-abcdef123456/", result)
        self.assertNotIn("0123456789abcdef", result)
        self.assertIn('"sign":"***"', result)

    def test_source_filter_applies_identifier_mode(self):
        record = logging.LogRecord(
            "broker_agent", logging.INFO, __file__, 1,
            "device %s at %s", (UUID, IP), None)
        RedactionFilter(Redactor(b"secret"), identifiers=False).filter(record)
        self.assertIn(UUID, record.args[0])
        self.assertIn(IP, record.args[1])


if __name__ == "__main__":
    unittest.main()
