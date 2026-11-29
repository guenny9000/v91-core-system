#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
sd_notify-Protokollbaustein fuer das Alsfeld-Aktivierungsgate
(Issue #101, Korrektur 1: ein Unit-File mit Type=notify und
WatchdogSec=30s erzwingt echte sd_notify(3)-Meldungen; ohne
READY=1 startet der Dienst nie, ohne periodische WATCHDOG=1-Meldungen
startet systemd ihn neu. WATCHDOG != KERNEL-RESTART: WatchdogSec
bedeutet Prozess-Neustart durch systemd, keine Hardware-Garantie).

Was dieses Modul LEISTET (Protokoll, injizierbar, deterministisch
testbar): Meldungen bauen (READY/WATCHDOG/STATUS/RELOADING/STOPPING),
NOTIFY_SOCKET und WATCHDOG_USEC fail-closed lesen, EIN AF_UNIX-
Datagramm je notify()-Aufruf senden, Heartbeat-Intervall
(WATCHDOG_USEC/2, systemd-Konvention) herleiten, eine BEGRENZTE
Taktfolge (beat, iterations >= 0, injizierbarer sleep) ausfuehren.

Was es BEWUSST NICHT leistet (Ehrliche Grenzen):
- KEIN Daemon, KEIN Endlos-Loop (Dauerbetrieb = aufrufender
  Host-Prozess/OS-Timer; SCRIPTED != INSTALLED).
- WATCHDOG != MESSRICHTIGKEIT: Ein Heartbeat belegt
  Prozess-Lebendigkeit, nicht die Korrektheit von Messwerten
  (UNKNOWN != PASS).
- Abstract sockets (@-Praefix) sind Protokoll-default, aber auf
  einem echten systemd-Host NICHT GEPRUEFT (lokal kein systemd).
- Datagramm-Versand ohne Empfaenger schlaegt fehl und wird NICHT
  als Erfolg gemeldet (fail-closed, SENT != DELIVERED).

Exit-Codes (deterministisch):
- 0 Meldung(en) gesendet bzw. Self-Check-Mechanismus geprueft
- 1 Nutzungs-/Eingabefehler (fehlendes/ungueltiges Argument)
- 3 I/O-Fehler (NOTIFY_SOCKET ungueltig oder Versand fehlgeschlagen;
  beides ist ein Betriebsfehler, KEIN erfundener Erfolg)
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from typing import Callable, Mapping, Optional

EXIT_OK = 0
EXIT_USAGE = 1
EXIT_IO = 3

MSG_READY = "READY=1"
MSG_WATCHDOG = "WATCHDOG=1"
MSG_RELOADING = "RELOADING=1"
MSG_STOPPING = "STOPPING=1"


class SdNotifyError(Exception):
    """Fail-closed Fehler: ungueltiger Socket-Pfad oder Versandfehler."""


def _default_send(socket_path: str, payload: str) -> None:
    """Ein echtes AF_UNIX-Datagramm an den notify-socket senden."""
    path = socket_path
    family = socket.AF_UNIX
    if path.startswith("@"):
        # Abstrakter Socket: systemd ersetzt das fuehrende '@' durch NUL.
        path = "\0" + path[1:]
    if not path.startswith("\0") and not os.path.isabs(path):
        raise SdNotifyError("relativer socket-pfad verworfen: %r" % socket_path)
    try:
        sock = socket.socket(family, socket.SOCK_DGRAM)
    except OSError as exc:
        raise SdNotifyError("socket nicht oeffenbar: %s" % exc) from exc
    try:
        sock.connect(path)
        sock.sendall(payload.encode("utf-8"))
    except OSError as exc:
        raise SdNotifyError("versand fehlgeschlagen: %s" % exc) from exc
    finally:
        sock.close()


class SdNotify:
    """Bounded sd_notify-Client; send_fn ist injizierbar (Tests: kein Netz)."""

    def __init__(
        self,
        env: Optional[Mapping[str, str]] = None,
        send_fn: Optional[Callable[[str, str], None]] = None,
    ) -> None:
        self._env = dict(os.environ if env is None else env)
        self._send_fn = send_fn if send_fn is not None else _default_send
        self._sent: list[tuple[str, str]] = []

    @property
    def socket_path(self) -> Optional[str]:
        """NOTIFY_SOCKET oder None (nicht konfiguriert ist NICHT falsch)."""
        value = self._env.get("NOTIFY_SOCKET", "")
        return value if value else None

    @property
    def watchdog_usec(self) -> Optional[int]:
        raw = self._env.get("WATCHDOG_USEC", "")
        if not raw:
            return None
        try:
            usec = int(raw)
        except ValueError:
            raise SdNotifyError("WATCHDOG_USEC keine ganze Zahl: %r" % raw)
        if usec <= 0:
            raise SdNotifyError("WATCHDOG_USEC muss positiv sein: %r" % raw)
        return usec

    def heartbeat_interval_seconds(self) -> Optional[float]:
        """systemd-Konvention: laeuft die Haelfte von WatchdogSec."""
        usec = self.watchdog_usec
        if usec is None:
            return None
        return usec / 2.0 / 1_000_000.0

    def notify(self, *messages: str) -> bool:
        """EIN Datagramm mit allen Meldungen; False wenn kein Socket konfiguriert."""
        if not messages:
            raise SdNotifyError("notify ohne Meldung ist unzulaessig")
        for message in messages:
            if "=" not in message:
                raise SdNotifyError("meldung ohne '=' verworfen: %r" % message)
            if "\n" in message:
                raise SdNotifyError("meldung mit zeilenumbruch verworfen: %r" % message)
        path = self.socket_path
        if path is None:
            return False
        payload = "\n".join(messages) + "\n"
        self._send_fn(path, payload)
        self._sent.append((path, payload))
        return True

    def ready(self) -> bool:
        return self.notify(MSG_READY)

    def heartbeat(self) -> bool:
        return self.notify(MSG_WATCHDOG)

    def reloading(self) -> bool:
        return self.notify(MSG_RELOADING)

    def stopping(self) -> bool:
        return self.notify(MSG_STOPPING)

    def status(self, text: str) -> bool:
        if "\n" in text:
            raise SdNotifyError("status-text mit zeilenumbruch verworfen")
        return self.notify("STATUS=%s" % text)

    def beat(self, iterations: int, sleep_fn: Optional[Callable[[float], None]] = None) -> int:
        """BEGRENZTE Taktfolge: iterations >= 0, injizierbarer sleep.

        KEIN Endlos-Loop: iterations ist Pflicht; der aufrufende
        Host-Prozess entscheidet ueber Dauerbetrieb (Dauerbetrieb
        != Python-Loop, OS-Timer-Regel).
        """
        if not isinstance(iterations, int) or isinstance(iterations, bool) or iterations < 0:
            raise SdNotifyError("iterations muss ganze Zahl >= 0 sein: %r" % (iterations,))
        interval = self.heartbeat_interval_seconds()
        if iterations > 0 and interval is None:
            raise SdNotifyError("beat ohne WATCHDOG_USEC ist unzulaessig (fail-closed)")
        if interval is not None and interval <= 0:
            raise SdNotifyError("heartbeat-intervall muss positiv sein: %r" % interval)
        sent = 0
        for index in range(iterations):
            if index > 0:
                if sleep_fn is None:
                    time.sleep(interval)
                else:
                    sleep_fn(interval)
            if self.heartbeat():
                sent += 1
        return sent


def self_check(env: Optional[Mapping[str, str]] = None) -> dict:
    """Mechanismus-Pruefung OHNE Versand: Konfigurationsstand ehrlich melden."""
    client = SdNotify(env=env)
    try:
        interval = client.heartbeat_interval_seconds()
        usec = client.watchdog_usec
    except SdNotifyError as exc:
        return {
            "schema": "v91.sd_notify.selfcheck.v1",
            "notify_socket": client.socket_path,
            "watchdog_usec": None,
            "heartbeat_interval_seconds": None,
            "status": "KONFIGURATION_UNGUELTIG",
            "detail": str(exc),
            "betrieb": "NICHT_GEPRUEFT",
        }
    return {
        "schema": "v91.sd_notify.selfcheck.v1",
        "notify_socket": client.socket_path,
        "watchdog_usec": usec,
        "heartbeat_interval_seconds": interval,
        "status": "SOCKET_GEFUNDEN" if client.socket_path else "NICHT_KONFIGURIERT",
        "betrieb": "NICHT_GEPRUEFT",
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sd_notify_heartbeat",
        description="sd_notify-Protokollbaustein (Alsfeld-Gate #101, Korrektur 1)",
    )
    parser.add_argument("--self-check", action="store_true", help="Konfiguration pruefen, kein Versand")
    parser.add_argument("--ready", action="store_true", help="READY=1 senden")
    parser.add_argument("--heartbeat", action="store_true", help="EIN WATCHDOG=1 senden")
    parser.add_argument("--once", action="store_true", help="READY=1 + WATCHDOG=1 in einem Datagramm")
    parser.add_argument("--status", default=None, help="STATUS=... senden")
    parser.add_argument(
        "--beat", type=int, default=None,
        help="BEGRENZTE Taktfolge von N Heartbeats (N >= 0; kein Endlos-Loop)",
    )
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True))
        return EXIT_OK

    client = SdNotify()
    try:
        if args.once:
            # EIN Datagramm mit beiden Meldungen (systemd-Konvention).
            if not client.notify(MSG_READY, MSG_WATCHDOG):
                print("NICHT_KONFIGURIERT: NOTIFY_SOCKET fehlt", file=sys.stderr)
                return EXIT_USAGE
        if args.ready and not client.ready():
            print("NICHT_KONFIGURIERT: NOTIFY_SOCKET fehlt", file=sys.stderr)
            return EXIT_USAGE
        if args.heartbeat and not client.heartbeat():
            print("NICHT_KONFIGURIERT: NOTIFY_SOCKET fehlt", file=sys.stderr)
            return EXIT_USAGE
        if args.status is not None and not client.status(args.status):
            print("NICHT_KONFIGURIERT: NOTIFY_SOCKET fehlt", file=sys.stderr)
            return EXIT_USAGE
        if args.beat is not None:
            client.beat(args.beat)
        if not (args.once or args.ready or args.heartbeat or args.status is not None or args.beat is not None):
            print("keine Aktion angegeben (--self-check oder Aktion erforderlich)", file=sys.stderr)
            return EXIT_USAGE
    except SdNotifyError as exc:
        print("SdNotifyError: %s" % exc, file=sys.stderr)
        return EXIT_IO
    return EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
