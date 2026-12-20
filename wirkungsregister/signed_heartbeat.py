"""
Signierte Heartbeats für das Wirkungsregister (Issue #37, Punkte 2, 3, 5, 6).

- Kanonische Serialisierung (sortierte Keys, keine Leerzeichen) vor dem Signieren
- Ed25519-Signatur über die kanonische Payload (Nonce und Zeitstempel sind Teil der Payload)
- Verifikation nur gegen eine Registry bekannter Peer-Public-Keys
- Anti-Replay: Zeitfenster (TTL) plus Nonce-Cache, der abgelaufene Einträge entfernt

Benötigt: pip install cryptography
"""

import json
import os
import time
from base64 import b64decode, b64encode

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

DEFAULT_TTL_SECONDS = 30


def kanonisieren(payload: dict) -> bytes:
    """Deterministischer Bytestream der Payload (Punkt 2)."""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def neues_schluesselpaar() -> tuple[Ed25519PrivateKey, str]:
    """Erzeugt ein Ed25519-Schlüsselpaar. Gibt (privat, öffentlicher Schlüssel als Hex) zurück."""
    privat = Ed25519PrivateKey.generate()
    oeffentlich_hex = privat.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    ).hex()
    return privat, oeffentlich_hex


class SignedHeartbeatManager:
    def __init__(self, node_id, private_key=None, trusted_peers=None, ttl_seconds=DEFAULT_TTL_SECONDS):
        """
        node_id:       eigene Knoten-ID
        private_key:   Ed25519PrivateKey zum Signieren (None = nur Verifikation möglich)
        trusted_peers: Dict {node_id: public_key_hex} – nur diese Peers werden akzeptiert
        ttl_seconds:   erlaubte Abweichung des Zeitstempels in Sekunden
        """
        self.node_id = str(node_id).strip()
        self.private_key = private_key
        self.trusted_peers = dict(trusted_peers or {})
        self.ttl = ttl_seconds
        self._nonces = {}  # nonce -> Zeitpunkt, ab dem der Eintrag gelöscht werden darf

    def heartbeat_erzeugen(self, metrics: dict) -> dict:
        """Erzeugt einen signierten Heartbeat (Punkt 3)."""
        if self.private_key is None:
            raise RuntimeError("Kein privater Schlüssel: Heartbeat kann nicht signiert werden.")

        payload = {
            "node_id": self.node_id,
            "timestamp": int(time.time()),
            "nonce": os.urandom(16).hex(),
            "metrics": metrics,
        }
        signatur = self.private_key.sign(kanonisieren(payload))
        return {"payload": payload, "signature": b64encode(signatur).decode("ascii")}

    def _nonces_aufraeumen(self, jetzt: float) -> None:
        abgelaufen = [n for n, ablauf in self._nonces.items() if ablauf < jetzt]
        for n in abgelaufen:
            del self._nonces[n]

    def heartbeat_verifizieren(self, envelope: dict) -> tuple[bool, str]:
        """Prüft Peer-Trust, Zeitfenster, Replay und Signatur (Punkte 5 und 6)."""
        if not isinstance(envelope, dict):
            return False, "ABGELEHNT: Envelope ist kein Objekt."

        payload = envelope.get("payload")
        sig_b64 = envelope.get("signature")
        if not isinstance(payload, dict) or not isinstance(sig_b64, str):
            return False, "ABGELEHNT: Unvollständiger Heartbeat-Envelope."

        node_id = payload.get("node_id")
        ts = payload.get("timestamp")
        nonce = payload.get("nonce")
        if (not isinstance(node_id, str) or not node_id
                or not isinstance(ts, int) or isinstance(ts, bool)
                or not isinstance(nonce, str) or not nonce):
            return False, "ABGELEHNT: Pflichtfelder node_id, timestamp oder nonce fehlen oder sind ungültig."

        # Punkt 5: nur bekannte Peers
        pub_hex = self.trusted_peers.get(node_id)
        if pub_hex is None:
            return False, f"ABGELEHNT (Unbekannter Peer): '{node_id}' ist nicht in der trusted_peer_registry."

        # Punkt 6: Zeitfenster
        jetzt = time.time()
        if abs(jetzt - ts) > self.ttl:
            return False, f"ABGELEHNT (Anti-Replay): Zeitstempel außerhalb des {self.ttl}s-Fensters."

        self._nonces_aufraeumen(jetzt)
        if nonce in self._nonces:
            return False, "ABGELEHNT (Replay): Nonce wurde bereits verarbeitet."

        # Punkt 5: kryptografische Prüfung der Signatur
        try:
            signatur = b64decode(sig_b64, validate=True)
            schluessel = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
            schluessel.verify(signatur, kanonisieren(payload))
        except (InvalidSignature, ValueError, TypeError):
            return False, "ABGELEHNT (Signatur): Signatur passt nicht zur Payload oder zum Peer-Schlüssel."

        # Nonce erst nach bestandener Prüfung merken; Eintrag gilt bis Ende des Zeitfensters
        self._nonces[nonce] = ts + self.ttl
        return True, "VERIFIED_ORIGIN: Signatur und Zeitfenster geprüft."


if __name__ == "__main__":
    privat, pub_hex = neues_schluesselpaar()
    sender = SignedHeartbeatManager("VB-Alsfeld-01", private_key=privat)
    empfaenger = SignedHeartbeatManager("VB-Lauterbach-02", trusted_peers={"VB-Alsfeld-01": pub_hex})

    hb = sender.heartbeat_erzeugen({"watt_grundlast": 142.5})
    print("1. Gültig:          ", empfaenger.heartbeat_verifizieren(hb))
    print("2. Replay:          ", empfaenger.heartbeat_verifizieren(hb))

    manipuliert = json.loads(json.dumps(sender.heartbeat_erzeugen({"watt_grundlast": 10})))
    manipuliert["payload"]["metrics"]["watt_grundlast"] = 1
    print("3. Manipuliert:     ", empfaenger.heartbeat_verifizieren(manipuliert))

    fremd_privat, _ = neues_schluesselpaar()
    gefaelscht = SignedHeartbeatManager("VB-Alsfeld-01", private_key=fremd_privat).heartbeat_erzeugen({"x": 1})
    print("4. Falscher Schlüssel:", empfaenger.heartbeat_verifizieren(gefaelscht))

    unbekannt = SignedHeartbeatManager("VB-Fremd-99", private_key=privat).heartbeat_erzeugen({"x": 1})
    print("5. Unbekannter Peer:", empfaenger.heartbeat_verifizieren(unbekannt))
