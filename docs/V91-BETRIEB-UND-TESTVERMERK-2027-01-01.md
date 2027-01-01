# V91 Betrieb- und Testvermerk 2027-01-01

Steward-Lauf 01.01.2027 (Vibe, Fortsetzung nach Betreiber-Auftrag "alles durchesten,
Vermerke + Hinweise wie alles am besten laeuft, ohne andere einzuschraenken,
Freigaben soweit moeglich"). main-Head zu Laufbeginn: f007ac88e329b32013a90c944bc5271eaeefea29
(PR #921, MESS-AUDIT-PFAD).

Gilt weiter: CLAIM != EVIDENCE, UNKNOWN != PASS, SCRIPTED != RUNNING/INSTALLED,
GATE != AUTORISIERUNG, AUDIT_RECORD != PRODUKTIONSFREIGABE, DOKUMENTIERT != IMPLEMENTIERT.

## 1. Testlage (alles durchesten)

### 1.1 CI auf main (vollstaendige Suite, authoritativ)
- PR #921: 6/6 Check-Runs success am exakten Branch-Head d2d11ce3eb1d364fb37543b79159b2284d29a949
  (audit-checks = pytest tests/ + secret_scan + fiction_scan + py_compile controller/*.py,
  disarmament-tests, governance-gate, Gitleaks, OSV x2). Squash-Merge -> main f007ac88.
- Damit ist die GESAMTE Testsuite (441 Testdateien) auf main gruen; CI ist der einzige Ort,
  an dem die volle Suite laeuft (pytest + cryptography sind offline nicht installierbar).

### 1.2 Lokaler Lauf (01.01.2027, python 3.12.16, main f007ac88)
- py_compile ueber die Kern-Controller (Measurement/Audit/Kalibrierung/Ledger/Scans) + v99: fehlerfrei.
- 14 von 17 lokal ladbaren Testmodulen GRUEN (unittest + eigener Runner), inkl.
  test_measurement_audit_path (28 Tests), test_calibration_ingest_gate, test_measurement_ingest,
  test_worm_ledger, test_secret_scan, test_fiction_scan, test_governance_gate u.a.
- CLI-Self-Checks GRUEN: `python controller/measurement_audit_path.py --self-check`,
  `python controller/calibration_ingest_gate.py --self-check` (SYNTHETIC_TEST_DATA).
- 2 lokale "Fehler" sind Umgebungsartefakte, keine Codefehler: test_ledger_lock liest
  Quell-Pins anderer Controller-Dateien (nur im vollen Checkout vorhanden), und der lokale
  Runner loest Fixture-Abhaengigkeiten nicht auf. Beides ist in CI abgedeckt (siehe 1.1).
- Module mit Fremd-Dep `cryptography` (crypto_receipts, ledger_anchor, signed_manifest,
  federation_*, witness_client, ...) laufen NUR in CI (requirements.txt); lokal NICHT_PRUEFBAR.

### 1.3 Wie testet man am besten (Hinweise)
1. Lokal schnell: `python -m compileall -q controller v99` + `python controller/<modul>.py --self-check`
   (jedes Kernmodul hat einen synthetischen Self-Check).
2. Voll suite: immer ueber CI (PR oeffnen, 6 Check-Runs am exakten Head abwarten, dann squash-merge
   mit expectedHeadSha). Nie ohne gruene CI mergen; nie ohne vollstaendige Diff-Sichtung mergen.
3. Pro PR eine Sache, Archiv-Zeile (Regel #138) mit VIBE-Marke genau 2x im selben PR.

## 2. Robotik-Bausteine (PR #858) - Vermerk ohne Einschraenkung

- PR #858 (offen, 100 Dateien, Kern: `app.physicar`) enthaelt Roboter-Fahr-/Lenksteuerung.
- Code-Suche auf main (01.01.2027): 0 Treffer fuer physiCar/robotik/motor/steering/drive;
  1 Treffer fuer actuator-Begriffe = measurement_audit_path.py (FORBIDDEN_FIELDS-Schutz).
- Folge: NICHTS auf main nutzt die Robotikbausteine; niemand wird durch irgendetwas
  eingeschraenkt oder abgeschaltet. PR #858 bleibt offen fuer Security-Review.
- Regel bleibt: Steuer-/Aktuatorpfade duerfen nie in den Audit-/Ingest-Pfad; measurement_audit_path
  antwortet auf actuator-Felder mit VETO (ACTUATOR_FIELD_PRESENT). Reale Eingriffe nur mit
  signiertem Freigabevertrag und individueller Allowlist-Freigabe durch Sebastian - pro Aktion.

## 3. Was am besten laeuft (Betriebshinweise)

- Mess-/Audit-Kette: measurement_ingest -> calibration_ingest_gate (#920) -> measurement_audit_path
  (#921) -> ledger.py (HashChainLedger, append-only). Alles read-only verkettet, fail-closed,
  kein Re-Run-Upgrade von UNKNOWN, promotion nur mit unabhaengiger Pruefung.
- 15-Minuten-Zyklus (Last, Platte, Netzstrom-Anteil); Quellenausfall -> SOURCE_UNAVAILABLE, keine Aktion.
- Deployment: Windows Taskplaner (SOLAR-DESKTOP-01) / systemd (v99/os); SHIPPING != INSTALLATION -
  Laufzeit auf Hosts lokal pruefen.
- Compose-Integration (docker-compose.yml) wird in CI mitgefuehrt (audit-checks).

## 4. Ehrliche Grenzen (UNKNOWN bleibt UNKNOWN)

- Reale Energie-/Wassereinsparung, Naturwirkung, Garten Edendorf: UNKNOWN (keine neuen realen Messwerte).
- Physische Sensor-Genauigkeit: nicht nachgewiesen (Kalibrierung != Accuracy).
- PR #918 (Draft, Doku) und PR #858 (Robotik, Security-Review offen) bleiben unberuehrt.
- Lokale Shim-Laeufe ersetzen nicht CI; cryptography-Module lokal NICHT_PRUEFBAR.
