"""
Tests fuer controller/sd_notify_heartbeat.py (Alsfeld-Gate #101,
Korrektur 1): Meldungsformat, fail-closed Konfiguration, injizierbarer
Versand (KEIN Netz in Tests ausser echtem lokalen AF_UNIX-Datagramm im
eigenen tempdir), BEGRENZTE Taktfolge, Self-Check, CLI-Exit-Codes.
WATCHDOG != MESSRICHTIGKEIT, SCRIPTED != INSTALLED.
"""
import importlib.util
import json
import os
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import sd_notify_heartbeat as snh
from controller.sd_notify_heartbeat import SdNotify, SdNotifyError, _default_send

ENV_SOCKET = {"NOTIFY_SOCKET": "/run/v91-notify"}
ENV_FULL = {"NOTIFY_SOCKET": "/run/v91-notify", "WATCHDOG_USEC": "30000000"}


class Capture:
    """Injizierbarer Versand: zaehlt Payloads, kein echter Socket."""

    def __init__(self):
        self.calls = []

    def __call__(self, path, payload):
        self.calls.append((path, payload))


class HeaderPolicyTest(unittest.TestCase):
    def test_module_carries_required_header(self):
        module_path = Path(__file__).resolve().parents[1] / "controller" / "sd_notify_heartbeat.py"
        head = "\n".join(module_path.read_text(encoding="utf-8").splitlines()[:15])
        for line in (
            "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
            "STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)",
            "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
        ):
            self.assertIn(line, head)


class MessageFormatTest(unittest.TestCase):
    def test_ready_payload_is_single_line_datagram(self):
        cap = Capture()
        client = SdNotify(env=ENV_SOCKET, send_fn=cap)
        self.assertTrue(client.ready())
        self.assertEqual(cap.calls, [("/run/v91-notify", "READY=1\n")])

    def test_combined_ready_and_watchdog_one_datagram(self):
        cap = Capture()
        client = SdNotify(env=ENV_SOCKET, send_fn=cap)
        self.assertTrue(client.notify(snh.MSG_READY, snh.MSG_WATCHDOG))
        self.assertEqual(len(cap.calls), 1)
        self.assertEqual(cap.calls[0][1], "READY=1\nWATCHDOG=1\n")

    def test_status_message_format(self):
        cap = Capture()
        client = SdNotify(env=ENV_SOCKET, send_fn=cap)
        self.assertTrue(client.status("v91 pipeline aktiv"))
        self.assertEqual(cap.calls[0][1], "STATUS=v91 pipeline aktiv\n")

    def test_message_without_equals_rejected(self):
        client = SdNotify(env=ENV_SOCKET, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.notify("READY")

    def test_message_with_newline_rejected(self):
        client = SdNotify(env=ENV_SOCKET, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.notify("STATUS=zeile\nzwei")

    def test_notify_without_messages_rejected(self):
        client = SdNotify(env=ENV_SOCKET, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.notify()

    def test_missing_socket_returns_false_not_fake_success(self):
        client = SdNotify(env={}, send_fn=Capture())
        self.assertFalse(client.ready())
        self.assertIsNone(client.socket_path)


class WatchdogConfigTest(unittest.TestCase):
    def test_watchdog_usec_parsed(self):
        self.assertEqual(SdNotify(env=ENV_FULL).watchdog_usec, 30_000_000)

    def test_heartbeat_interval_is_half_watchdog(self):
        self.assertEqual(SdNotify(env=ENV_FULL).heartbeat_interval_seconds(), 15.0)

    def test_missing_watchdog_is_none_not_zero(self):
        client = SdNotify(env=ENV_SOCKET, send_fn=Capture())
        self.assertIsNone(client.watchdog_usec)
        self.assertIsNone(client.heartbeat_interval_seconds())

    def test_invalid_watchdog_rejected(self):
        client = SdNotify(env={"WATCHDOG_USEC": "abc"}, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.watchdog_usec

    def test_nonpositive_watchdog_rejected(self):
        client = SdNotify(env={"WATCHDOG_USEC": "0"}, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.watchdog_usec


class BoundedBeatTest(unittest.TestCase):
    def test_beat_sends_exactly_n_heartbeats(self):
        cap = Capture()
        sleeps = []
        client = SdNotify(env=ENV_FULL, send_fn=cap)
        sent = client.beat(3, sleep_fn=sleeps.append)
        self.assertEqual(sent, 3)
        self.assertEqual([p for _, p in cap.calls], ["WATCHDOG=1\n"] * 3)
        self.assertEqual(sleeps, [15.0, 15.0])

    def test_beat_zero_iterations_sends_nothing(self):
        cap = Capture()
        client = SdNotify(env=ENV_FULL, send_fn=cap)
        self.assertEqual(client.beat(0, sleep_fn=lambda _s: None), 0)
        self.assertEqual(cap.calls, [])

    def test_beat_without_watchdog_fails_closed(self):
        client = SdNotify(env=ENV_SOCKET, send_fn=Capture())
        with self.assertRaises(SdNotifyError):
            client.beat(1, sleep_fn=lambda _s: None)

    def test_beat_rejects_negative_and_float(self):
        client = SdNotify(env=ENV_FULL, send_fn=Capture())
        for bad in (-1, 1.5, True):
            with self.assertRaises(SdNotifyError):
                client.beat(bad, sleep_fn=lambda _s: None)


class DefaultSendTest(unittest.TestCase):
    def _recv(self, server):
        server.settimeout(5)
        return server.recv(4096).decode("utf-8")

    def test_real_unix_datagram_socket(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "notify.sock")
            server = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
            server.bind(path)
            try:
                _default_send(path, "READY=1\n")
                self.assertEqual(self._recv(server), "READY=1\n")
            finally:
                server.close()

    def test_abstract_socket_prefix(self):
        server = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        server.bind("\0v91-test-abstract-notify")
        try:
            _default_send("@v91-test-abstract-notify", "WATCHDOG=1\n")
            self.assertEqual(self._recv(server), "WATCHDOG=1\n")
        finally:
            server.close()

    def test_relative_path_rejected(self):
        with self.assertRaises(SdNotifyError):
            _default_send("kein/absoluter/pfad", "READY=1\n")

    def test_dead_socket_is_io_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "verschwunden.sock")
            with self.assertRaises(SdNotifyError):
                _default_send(path, "READY=1\n")


class SelfCheckTest(unittest.TestCase):
    def test_unconfigured_is_reported_honestly(self):
        report = snh.self_check({})
        self.assertEqual(report["status"], "NICHT_KONFIGURIERT")
        self.assertEqual(report["betrieb"], "NICHT_GEPRUEFT")
        self.assertIsNone(report["heartbeat_interval_seconds"])
        self.assertEqual(report["schema"], "v91.sd_notify.selfcheck.v1")

    def test_configured_reports_interval(self):
        report = snh.self_check(ENV_FULL)
        self.assertEqual(report["status"], "SOCKET_GEFUNDEN")
        self.assertEqual(report["heartbeat_interval_seconds"], 15.0)
        self.assertEqual(report["betrieb"], "NICHT_GEPRUEFT")

    def test_invalid_watchdog_is_configuration_error(self):
        report = snh.self_check({"WATCHDOG_USEC": "abc"})
        self.assertEqual(report["status"], "KONFIGURATION_UNGUELTIG")
        self.assertIsNone(report["watchdog_usec"])


class CliTest(unittest.TestCase):
    def test_no_action_is_usage_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(snh.main([]), 1)

    def test_action_without_socket_is_usage_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(snh.main(["--ready"]), 1)

    def test_self_check_exit_zero_without_socket(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(snh.main(["--self-check"]), 0)

    def test_self_check_report_keys(self):
        report = snh.self_check(ENV_FULL)
        for key in ("notify_socket", "watchdog_usec", "heartbeat_interval_seconds", "status", "betrieb"):
            self.assertIn(key, report)


if __name__ == "__main__":
    unittest.main()
