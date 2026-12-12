"""Auxiliary MQTT TLS policy and real handshake checks."""
import ipaddress
import socket
import ssl
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from mqtt_tls import build_context


def _key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _ca():
    key = _key()
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Test CA")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=1))
            .not_valid_after(now + timedelta(days=30))
            .add_extension(x509.BasicConstraints(ca=True, path_length=None),
                           critical=True)
            .add_extension(
                x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
                critical=False)
            .add_extension(
                x509.KeyUsage(digital_signature=False, content_commitment=False,
                              key_encipherment=False, data_encipherment=False,
                              key_agreement=False, key_cert_sign=True,
                              crl_sign=True, encipher_only=False,
                              decipher_only=False), critical=True)
            .sign(key, hashes.SHA256()))
    return key, cert


def _server_cert(ca_key, ca_cert, san):
    key = _key()
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder()
            .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Broker")]))
            .issuer_name(ca_cert.subject).public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=1))
            .not_valid_after(now + timedelta(days=30))
            .add_extension(x509.SubjectAlternativeName(san), critical=False)
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(
                    ca_key.public_key()), critical=False)
            .sign(ca_key, hashes.SHA256()))
    return key, cert


class MqttTlsTest(unittest.TestCase):
    def test_context_requires_chain_and_hostname(self):
        context = build_context()
        self.assertTrue(context.check_hostname)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)

    def _handshake(self, san):
        ca_key, ca_cert = _ca()
        server_key, server_cert = _server_cert(ca_key, ca_cert, san)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ca_path = root / "ca.pem"
            cert_path = root / "server.pem"
            key_path = root / "server.key"
            ca_path.write_bytes(ca_cert.public_bytes(serialization.Encoding.PEM))
            cert_path.write_bytes(
                server_cert.public_bytes(serialization.Encoding.PEM)
                + ca_cert.public_bytes(serialization.Encoding.PEM))
            key_path.write_bytes(server_key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption()))
            server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_context.load_cert_chain(cert_path, key_path)
            listener = socket.socket()
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]

            def serve():
                try:
                    connection, _ = listener.accept()
                    with server_context.wrap_socket(connection, server_side=True):
                        pass
                except Exception:
                    pass

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            try:
                context = build_context(str(ca_path))
                with socket.create_connection(("127.0.0.1", port), timeout=3) as raw:
                    return context.wrap_socket(raw, server_hostname="127.0.0.1")
            finally:
                listener.close()
                thread.join(3)

    def test_wrong_hostname_is_rejected(self):
        with self.assertRaises(ssl.SSLCertVerificationError):
            self._handshake([x509.DNSName("wrong.example")])

    def test_matching_hostname_is_accepted(self):
        connection = self._handshake(
            [x509.IPAddress(ipaddress.ip_address("127.0.0.1"))])
        connection.close()


if __name__ == "__main__":
    unittest.main()
