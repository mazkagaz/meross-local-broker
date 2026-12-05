"""Regression test: concurrent MQTT frames must not interleave TLS writes.

The Local Agent used to drive paho with loop()/loop_forever() in the main
thread while its refresh thread published. Paho then called loop_write() from
the publishing thread too, so two threads could write into the same SSLSocket.
This test runs a real TLS MQTT server, lets Broker.start() install paho's
network thread, and publishes frames from several threads concurrently.
"""
from __future__ import annotations

import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

import broker_agent

FRAME_COUNT = 400
PUBLISHERS = 8


class _EmptyDb:
    def get_all_devices(self):
        return []

    def get_pending_unbinds(self):
        return []


def _openssl(*args: str) -> None:
    subprocess.run(
        ["openssl", *args], check=True, capture_output=True, text=True)


def _make_certificates(directory: Path):
    ca_key = directory / "ca.key"
    ca_crt = directory / "ca.crt"
    server_key = directory / "server.key"
    server_csr = directory / "server.csr"
    server_crt = directory / "server.crt"
    ext = directory / "server.ext"
    ext.write_text(
        "basicConstraints=CA:FALSE\n"
        "keyUsage=digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=IP:127.0.0.1\n",
        encoding="ascii")
    _openssl(
        "req", "-x509", "-newkey", "rsa:2048", "-nodes",
        "-keyout", str(ca_key), "-out", str(ca_crt),
        "-subj", "/CN=Local Agent test CA", "-days", "1", "-sha256",
        "-addext", "basicConstraints=critical,CA:TRUE",
        "-addext", "keyUsage=critical,keyCertSign,cRLSign")
    _openssl(
        "req", "-newkey", "rsa:2048", "-nodes",
        "-keyout", str(server_key), "-out", str(server_csr),
        "-subj", "/CN=127.0.0.1")
    _openssl(
        "x509", "-req", "-in", str(server_csr),
        "-CA", str(ca_crt), "-CAkey", str(ca_key),
        "-CAcreateserial", "-out", str(server_crt),
        "-days", "1", "-sha256", "-extfile", str(ext))
    return ca_crt, server_crt, server_key


def _take_packet(buffer: bytearray):
    """Return (packet_type, body), leaving the rest in buffer."""
    if len(buffer) < 2:
        return None
    multiplier = 1
    remaining = 0
    index = 1
    while True:
        if index >= len(buffer):
            return None
        value = buffer[index]
        index += 1
        remaining += (value & 0x7F) * multiplier
        if not value & 0x80:
            break
        multiplier *= 128
        if multiplier > 128 ** 3:
            raise ValueError("invalid MQTT remaining length")
    end = index + remaining
    if len(buffer) < end:
        return None
    packet_type = buffer[0] >> 4
    body = bytes(buffer[index:end])
    del buffer[:end]
    return packet_type, body


class TlsMqttServer:
    """Minimal TLS MQTT server: CONNECT, SUBSCRIBE, PUBLISH and PINGREQ."""

    def __init__(self, cert_crt: Path, cert_key: Path):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(str(cert_crt), str(cert_key))
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(("127.0.0.1", 0))
        self.socket.listen(1)
        self.socket.settimeout(5)
        self.port = self.socket.getsockname()[1]
        self.subscribed = threading.Event()
        self.frames = []
        self.error = None
        self._stop = threading.Event()
        self.thread = threading.Thread(
            target=self._serve, name="test-mqtt-tls", daemon=True)
        self.thread.start()

    def _serve(self) -> None:
        try:
            connection, _ = self.socket.accept()
            connection.settimeout(10)
            with self.context.wrap_socket(
                    connection, server_side=True) as tls:
                buffer = bytearray()
                while not self._stop.is_set():
                    chunk = tls.recv(4096)
                    if not chunk:
                        break
                    buffer.extend(chunk)
                    while True:
                        packet = _take_packet(buffer)
                        if packet is None:
                            break
                        packet_type, body = packet
                        if not self._handle(tls, packet_type, body):
                            return
        except (ConnectionResetError, ssl.SSLEOFError, TimeoutError):
            pass
        except Exception as error:  # noqa: BLE001 - surfaced by the test
            if not self._stop.is_set():
                self.error = error

    def _handle(self, connection, packet_type: int, body: bytes) -> bool:
        if packet_type == 1:  # CONNECT
            connection.sendall(b"\x20\x02\x00\x00")
        elif packet_type == 8:  # SUBSCRIBE
            if len(body) < 2:
                raise ValueError("truncated SUBSCRIBE")
            packet_id = body[:2]
            position = 2
            topics = 0
            while position < len(body):
                length = int.from_bytes(body[position:position + 2], "big")
                position += 2 + length + 1
                topics += 1
            connection.sendall(
                bytes([0x90, 2 + topics]) + packet_id
                + bytes([0x02]) * topics)
            self.subscribed.set()
        elif packet_type == 3:  # PUBLISH, QoS 0
            if len(body) < 2:
                raise ValueError("truncated PUBLISH")
            topic_length = int.from_bytes(body[:2], "big")
            position = 2 + topic_length
            topic = body[2:position]
            self.frames.append((topic.decode("utf-8"), body[position:]))
        elif packet_type == 12:  # PINGREQ
            connection.sendall(b"\xd0\x00")
        elif packet_type == 14:  # DISCONNECT
            return False
        return True

    def close(self) -> None:
        self._stop.set()
        try:
            self.socket.close()
        except OSError:
            pass
        self.thread.join(timeout=5)


class ConcurrentFramesTest(unittest.TestCase):
    def test_concurrent_publishes_keep_every_tls_frame_intact(self):
        with tempfile.TemporaryDirectory() as directory:
            ca, certificate, key = _make_certificates(Path(directory))
            server = TlsMqttServer(certificate, key)
            broker = broker_agent.Broker(
                hostname="127.0.0.1", port=server.port,
                username="_agent", password="secret",
                cert_ca=str(ca), enable_bridging=False,
                device_timezone=None)
            try:
                with mock.patch.object(
                        broker._wildcard_capture, "start"), \
                        mock.patch.object(
                            broker._wildcard_capture, "stop"), \
                        mock.patch.object(
                            broker_agent, "dbhelper", _EmptyDb()):
                    broker.start()
                    self.assertTrue(
                        server.subscribed.wait(5),
                        "the agent did not subscribe over TLS")

                    expected = {
                        f"publisher={publisher};frame={index}".encode("ascii")
                        for publisher in range(PUBLISHERS)
                        for index in range(FRAME_COUNT // PUBLISHERS)
                    }
                    barrier = threading.Barrier(PUBLISHERS)

                    def publish(publisher: int) -> None:
                        barrier.wait()
                        for index in range(FRAME_COUNT // PUBLISHERS):
                            broker.c.publish(
                                "/_agent",
                                f"publisher={publisher};frame={index}"
                                .encode("ascii"))

                    with ThreadPoolExecutor(
                            max_workers=PUBLISHERS) as executor:
                        list(executor.map(publish, range(PUBLISHERS)))

                    deadline = time.monotonic() + 10
                    while len(server.frames) < len(expected) and \
                            time.monotonic() < deadline:
                        if server.error is not None:
                            break
                        time.sleep(0.01)

                    self.assertIsNone(server.error)
                    self.assertEqual(len(server.frames), len(expected))
                    self.assertEqual(
                        {payload for _, payload in server.frames}, expected)
                    self.assertTrue(
                        all(topic == "/_agent" for topic, _ in server.frames))
            finally:
                broker.setdown()
                server.close()


if __name__ == "__main__":
    unittest.main()
