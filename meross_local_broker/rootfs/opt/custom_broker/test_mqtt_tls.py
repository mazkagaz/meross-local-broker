"""Auxiliary MQTT TLS policy."""
import ssl
import unittest

from mqtt_tls import build_context


class MqttTlsTest(unittest.TestCase):
    def test_context_requires_chain_and_hostname(self):
        context = build_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)


if __name__ == "__main__":
    unittest.main()
