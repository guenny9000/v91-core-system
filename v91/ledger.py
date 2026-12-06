"""V91 WORM-Ledger: append-only JSONL mit SHA-256-Hashkette (nur Stdlib)."""
import hashlib, json, time, sys
from pathlib import Path

GENESIS = "0" * 64

def _hash(prev, ts, event, data):
    body = json.dumps({"prev": prev, "ts": ts, "event": event, "data": data},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()

class Ledger:
    def __init__(self, path="ledger.jsonl"):
        self.path = Path(path)

    def _last_hash(self):
        last = GENESIS
        if self.path.exists():
            with self.path.open() as f:
                for line in f:
                    if line.strip():
                        last = json.loads(line)["hash"]
        return last

    def append(self, event, data=None):
        data = data or {}
        prev, ts = self._last_hash(), time.time()
        e = {"prev": prev, "ts": ts, "event": event, "data": data,
             "hash": _hash(prev, ts, event, data)}
        with self.path.open("a") as f:
            f.write(json.dumps(e, sort_keys=True) + "\n")
            f.flush()
        return e

    def verify(self):
        prev, n = GENESIS, 0
        if self.path.exists():
            with self.path.open() as f:
                for i, line in enumerate(f, 1):
                    if not line.strip():
                        continue
                    try:
                        e = json.loads(line)
                        ok = (e["prev"] == prev and
                              e["hash"] == _hash(e["prev"], e["ts"], e["event"], e["data"]))
                    except (ValueError, KeyError):
                        ok = False
                    if not ok:
                        return {"valid": False, "broken_at_line": i, "entries": n}
                    prev, n = e["hash"], n + 1
        return {"valid": True, "entries": n, "head": prev}

if __name__ == "__main__":
    L = Ledger()
    if len(sys.argv) > 1 and sys.argv[1] == "verify":
        r = L.verify()
        print(f"[V91][{'OK' if r['valid'] else 'FAIL'}] {r}")
        sys.exit(0 if r["valid"] else 1)
    L.append("SELFTEST", {"note": "erster Eintrag"})
    print(L.verify())
