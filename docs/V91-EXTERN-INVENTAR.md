# V91 EXTERN-INVENTAR (Richtung EXTERN-AUS, 04.12.2026)

Betreiber-Richtung 04.12.2026: "Extern abschalten, was technisch
moeglich." Grenze bleibt dauerhaft: KEINE Eingriffe in fremde
Systeme (Ragnarok-Katalog, 6-Punkte-Grundsatz, FREIGABE !=
BERECHTIGUNG Dritter). Ausfuehrbar ist nur der EIGENE Wirkungskreis.

## 1. Regel: STANDARD = OFFLINE

controller/extern_scan.py inventiert statisch alle Netz-Primitive
im eigenen Baum (controller/, scripts/; tests/ und examples/ sind
ausgeschlossen). Jede Datei mit Netz-Primitiven muss in
EXTERN_REGISTRIERT mit Status stehen, sonst fail-closed:

- NICHT_REGISTRIERT: neue Netz-Rufstelle -> Scan rot.
- REGISTRIERUNG_VERALTET: Registrierung ohne Stelle -> Scan rot.
- REGISTRIERT != LEGITIMIERT: der Status dokumentiert, WARUM die
  Stelle existiert; er erteilt keine Abruf-Erlaubnis.
- SCAN != ABSCHALTUNG: der Scan schaltet nichts ab und ruft nichts
  auf; er verriegelt nur, dass keine externe Rufstelle unbemerkt
  in den Kern wandert (INVENTUR != EINGRIFF, UNKNOWN != PASS).

## 2. Inventar (Stand 04.12.2026, je Datei live am main gemessen)

Datei | Primitive | Status | Bedeutung
controller/iea_stats_adapter.py | urllib.request/urlopen | OPT_IN_ENV_KEY | nur mit env IEA_API_KEY (Key = Betreiber)
controller/fao_stats_adapter.py | urllib.request/urlopen | OPT_IN_ENV_KEY | nur mit env-Key (Betreiber)
controller/who_stats_adapter.py | urllib.request/urlopen | OPT_IN_ENV_KEY | nur mit env-Key (Betreiber)
controller/energy_charts_adapter.py | urllib.request/urlopen | OPT_IN_BETREIBER_LAUF | oeffentliche Quelle, nur RESOURCE_DAILY-Laeufe (#742)
controller/kern_bridge.py | urllib.request/urlopen | OPT_IN_FETCH | Kern-Bruecke, Abruf bewusst AUSSERHALB des Locks (#530)
controller/nachweis_check.py | urllib.request/urlopen | OPT_IN_INFO | Nachweis-Informationsabruf, ohne Token UNKNOWN
controller/alarm_delivery_adapter.py | urllib.request | OPT_IN_AUTORISIERT | Auslieferung nur mit Autorisierung (#520-Kette)
controller/telemetry_server.py | http.server | LOOPBACK_HTTP_SERVER | Eingehender Loopback, KEIN externer Abruf
controller/federation_transport.py | socket | VERBUND_OPT_IN | Verbund-Transport, opt-in (#103 bleibt offen)
controller/worker.py | socket (gethostname) | NUR_GETHOSTNAME | keine Verbindung, nur Hostname/PID
controller/sd_notify_heartbeat.py | socket AF_UNIX | AF_UNIX_LOCAL | systemd-notify, lokal, kein Netz
scripts/v91_emergency_supply.py | urlopen | OPT_IN_MANUELL | manueller Skript-Lauf, kein Daemon
controller/feed_reader_readonly.py | urllib.request | OPT_IN_BETREIBER_LAUF | explizit konfigurierte HTTPS-Feeds, nur ungepruefte Kandidaten

Nicht im Baum (gemessen 04.12.2026, 0 Treffer je): smtplib, ftplib,
telnetlib, websocket, paho, paramiko, httpx, requests.

## 3. Was heisst "abschaltbar"

- TECHNISCH ABSCHALTBAR OHNE CODE-ERGEBNISVERLUST: die drei
  Katalog-Adapter (IEA/FAO/WHO): ohne env-Key liefert poll_once
  bereits NICHT_GEPRUEFT/UNKNOWN. Abschalten = Key nicht setzen.
- ABSCHALTBAR DURCH BETREIBER-ENTSCHEID: energy-charts
  RESOURCE_DAILY-Lauefe (Auftrag 29.11.2026); Einstellung = Lauf
  nicht mehr beauftragen. KEIN Purge, Ledger bleibt unangetastet.
- NICHT ABSCHALTEN (Grundversorgung/Notfall-Kette): Alarm-Auslieferung
  und Notversorgungs-Skript bleiben verfuegbar; ISOLATE_NOT_DESTROY.
- LOCALE Socket-Nutzung (gethostname, AF_UNIX) ist kein Extern.

## 4. Grenzen

- INVENTAR != VOLLZUG: tatsaechliche Laufzeit-Abrufe entscheidet der
  Betreiber (Ausfuehrung bleibt allowlist-pflichtig je Aktion).
- CI != PRODUCTION: ein gruener Scan-Lauf belegt den Baum-Zustand
  zum Lauf-Zeitpunkt, nicht den Betrieb auf SOLAR-DESKTOP-01.
- DOKUMENTIERT != INSTALLIERT: die Abschalt-Entscheidung selbst
  ist NICHT getroffen; dieses Dokument inventiert nur.
- REUSE: Muster von secret_scan/fiction_scan (CLI --path, exit
  0/1/2); NO_DUPLICATE: je-Modul-Netz-Tests in tests/ bleiben
  alleinverbindlich fuer Modul-Kerne; der Scan ist baumweit.
