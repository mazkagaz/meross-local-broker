"""Wire checksum compatibility tests."""
import hashlib
import unittest

from constants import _SECRET
from messaging import verify_message_signature


class MessagingSignatureTest(unittest.TestCase):
    def test_valid_and_invalid_checksums(self):
        timestamp, nonce, params = 1_700_000_000_000, "nonce", "cGFyYW1z"
        signature = hashlib.md5(
            f"{_SECRET}{timestamp}{nonce}{params}".encode()).hexdigest()
        self.assertTrue(verify_message_signature(
            signature, timestamp, nonce, params))
        self.assertFalse(verify_message_signature(
            "0" * 32, timestamp, nonce, params))


if __name__ == "__main__":
    unittest.main()
