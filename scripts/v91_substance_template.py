import json
from datetime import datetime, timezone
from pathlib import Path


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_substance_template(
    *,
    klassifizierung: str = "simulation",
    ausgangswert: str = "TODO: Ausgangswert mit Einheit",
    brutto_gewinn: str = "TODO: Brutto-Gewinn mit Einheit",
    gegenrechnung: str = "TODO: Gegenrechnung/Trade-off",
    netto_bilanz: str = "TODO: Netto-Bilanz mit Einheit",
    unsicherheit: str = "TODO: Unsicherheit/Fehlerband",
) -> dict:
    return {
        "_v91_substance": {
            "ausgangswert": ausgangswert,
            "brutto_gewinn": brutto_gewinn,
            "gegenrechnung": gegenrechnung,
            "netto_bilanz": netto_bilanz,
            "unsicherheit": unsicherheit,
            "klassifizierung": klassifizierung,
            "created_at_utc": _timestamp(),
        }
    }


def inject_substance(record: dict, **kwargs) -> dict:
    if not isinstance(record, dict):
        raise TypeError("record must be a dict")
    patched = dict(record)
    patched.update(build_substance_template(**kwargs))
    return patched


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, payload: dict) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2, sort_keys=True)


if __name__ == "__main__":
    # CLI helper for local operator workflow
    import argparse

    parser = argparse.ArgumentParser(description="Inject V91 substance template into a JSON record")
    parser.add_argument("--input", required=True, help="Input JSON path")
    parser.add_argument("--output", required=True, help="Output JSON path")
    parser.add_argument("--klassifizierung", default="simulation", help="simulation|prognose|kapazitaet|messwert|praxistest")
    args = parser.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    payload = load_json(inp)
    patched = inject_substance(payload, klassifizierung=args.klassifizierung)
    save_json(out, patched)
    print(f"SUBSTANCE_TEMPLATE_INJECTED input={inp} output={out}")
