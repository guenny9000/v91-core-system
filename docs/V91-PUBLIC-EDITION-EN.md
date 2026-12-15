# V91 - Public Edition (without key management)

Status of this document: DERIVED TRANSLATION (EN) of
docs/V91-OEFFENTLICHE-AUSGABE.md (original dated 2026-12-13). The German
original is the BINDING reference. Where this translation deviates from
the original, the original prevails; deliberate deviations are marked
with DEVIATION. TRANSLATION != SECOND TRUTH. Date of this translation:
2026-12-15. Original state claim carried over unchanged:
DESCRIPTION OF THE CURRENT CODEBASE, no effectiveness claim.
DOCUMENTED != IMPLEMENTED != OPERATING.

## 1. Purpose of this document

Part of the V91 work is publicly usable; another part depends on keys,
signatures, tokens and credentials and therefore does NOT belong in a
public repository. So far this separation was only visible in scattered
places. This document draws the boundary in ONE place:

- What works here publicly: without an account, without keys, without
  network, locally executable without operator approval.
- What is deliberately left out: key management and everything that
  cannot be operated honestly without secrets.
- How duplicate structures will later be reconciled with the
  non-public repositories (operator task, openly documented).

Principle unchanged: CLAIM != EVIDENCE, UNKNOWN != PASS,
SCRIPTED != INSTALLED, TAMPER-EVIDENT != AUTHENTIC.

## 2. What works publicly (without keys)

| Component | Public location | Key needed | Evidence |
|---|---|---|---|
| Public vermerks (claim/evidence register) | controller/oeffentliche_vermerke.py | no | tests/test_oeffentliche_vermerke.py, --self-check |
| Hash chain as integrity base | controller/ledger.py | no | verify_chain, existing tests |
| Process lock for append-only files | controller/ledger_lock.py | no | existing tests |
| Secret patterns (secrets refused in the register) | controller/secret_scan.py | no | CI secret scan |
| MAX-BEST calculator (formulas, UNKNOWN propagation) | controller/max_best_rechner.py | no | docs/V91-MAX-BEST-RECHENBEISPIELE.md |
| Calibration bridge (measurement vs. sensor register) | controller/kalibrierungs_bruecke.py | no | own tests |
| World/peace monitor (read-only assessment) | controller/welt_friedens_monitor.py | no | own tests |
| Rules and guidelines | docs/ (e.g. V91-MAX-BEST-DAUERPROTOKOLL.md, V91-WELTBERICHT-REGELN.md) | no | documents, not measurements |

All listed components are stdlib-only and need neither an account nor a
network connection. A green test proves the tested path, not the effect
towards the outside (WIRKUNG AUSSEN != REGISTRIEREN INNEN - outside
effect differs from internal registration).

## 3. What is deliberately NOT part of the public edition

These parts stay in non-public repositories or with the operator and
are NOT rebuilt here:

- Key management: key generation, distribution, rotation, revocation,
  secret store, HSM/keystore integration.
- Signatures and non-repudiation: Ed25519 evidence, signed manifests,
  signed ledger checkpoints, bearer auth and guard toolkit of the
  Aurelia-Prisma line.
- Credentials of any kind: tokens, provider keys, certificates,
  private certificate chains, backup keys.

Reasons, honest and without polemics:

1. A public register containing key material is no longer a register
   but a damage. Secrets that once sit in a public history count as
   compromised.
2. A signature without clarified identity, distribution and revocation
   creates a security illusion: SIGNATURE != TRUTH. A signature proves
   that bytes match a key, not that the content is correct or the
   sender is authorized.
3. Therefore the deliberately weaker but honest promise applies here:
   TAMPER-EVIDENT. The SHA-256 chain detects changes to the recorded
   bytes; it does NOT prove WHO wrote, and it is not a WORM store.

The operator points on key rotation (Issue #239) and on publishing
further repositories (Issue #262) remain open, unchanged. This edition
does not replace them and does not bypass them.

## 4. The register: operation

File: one JSONL file per register (e.g. vermerke.jsonl). Integrity: the
existing hash chain from controller/ledger.py (REUSE,
NO_DUPLICATE_SYSTEMS - no second chain format is created).

```bash
# Add a vermerk with evidence (BELEGT requires source AND verification)
python3 -m controller.oeffentliche_vermerke anlegen vermerke.jsonl \
  --kennung baseline-2026-12-13 \
  --datum 2026-12-13T09:30:00+01:00 \
  --behauptung "Baseline load captured over 7 days with a submeter" \
  --status BELEGT \
  --quelle submeter-2026-12-13.csv \
  --pruefung "Daily sums recomputed against the meter reading" \
  --gewinn RESSOURCE

# Honestly open point (no evidence available)
python3 -m controller.oeffentliche_vermerke anlegen vermerke.jsonl \
  --kennung wind-site-open \
  --datum 2026-12-13T10:00:00+01:00 \
  --behauptung "Wind yield at the site is not measured" \
  --status NICHT_GEPRUEFT

# Verify (chain + schema), exit 0 = valid, 1 = finding, 2 = input error
python3 -m controller.oeffentliche_vermerke pruefen vermerke.jsonl

# Public view as a Markdown table
python3 -m controller.oeffentliche_vermerke exportieren vermerke.jsonl
```

DEVIATION (terminology): the status values are code identifiers of the
binding module and are kept in German: BELEGT (verified/documented),
NICHT_GEPRUEFT (not checked), NICHT_VERFUEGBAR (not available). The
same applies to the CLI verbs anlegen/pruefen/exportieren and the field
names kennung, datum, behauptung, quelle, pruefung, gewinn, bereich.
Changing them here would fork the schema; the German original and
controller/oeffentliche_vermerke.py remain binding.

### Schema (restricted, fail-closed)

| Field | Required | Rule |
|---|---|---|
| kennung | yes | A-Z a-z 0-9 . _ -, 3 to 64 chars, unique |
| datum | yes | ISO-8601, timezone-aware (naive times are refused) |
| behauptung | yes | text, 1 to 500 chars |
| status | yes | BELEGT, NICHT_GEPRUEFT, NICHT_VERFUEGBAR |
| quelle | if BELEGT | text, e.g. file name, measurement series, document |
| pruefung | if BELEGT | text: WHO/HOW verified |
| gewinn | no | NATUR, RESSOURCE, MENSCHHEIT, UNBENANNT (default) |
| bereich | no | text (e.g. island operation, garden village, repo) |

Refused: unknown fields, unknown status values, duplicate identifiers,
naive timestamps and values that look like credentials (patterns from
controller/secret_scan.py). A rejected vermerk is NOT partially
written.

The record time is the vermerk date: there is deliberately no server
clock and no time service (REPRODUCIBILITY > CONVENIENCE).

### Limits of the register

- REGISTER != TRUTH: BELEGT applies to the documented check case.
- One entry is not proof of outside effect.
- Anyone with write access to the file can rewrite the whole chain.
  An external anchor (published head hash) remains necessary if
  stronger guarantees are needed.
- No network, no daemon, no keys: SCRIPTED != RUNNING.

## 5. Participation without keys

1. Fork the repository, propose changes as a pull request.
2. No account with any service is needed to check the code locally;
   all listed components run stdlib-only.
3. A pull request is a PROPOSAL, not a right: APPROVAL !=
   AUTHORIZATION (FREIGABE != BERECHTIGUNG). Real interventions
   (switching, isolating, redirecting) stay allowlist-gated per
   action.
4. Claims without source and verification are not recorded as BELEGT.
   This is not a rule of distrust against persons but the working
   basis (CLAIM != EVIDENCE).

## 6. Duplicate structures: later reconciliation (open, operator)

The public edition does NOT replace the non-public repositories. It is
a keyless, verifiable subset. The reconciliation is the operator task
and explicitly open:

| Public edition | Non-public counterpart | Reconciliation status |
|---|---|---|
| Hash chain + register (ledger.py, oeffentliche_vermerke.py) | v91-audit-ledger (append-only records, signed artifacts) | OPEN: signature/key part stays there, chain part here |
| Evidence/claim fields | audit evidence, receipt store | OPEN: field-name comparison not performed |
| No auth layer | Aurelia-Prisma (bearer auth, guard toolkit) | OPEN: deliberately not rebuilt |
| Local check tools (stdlib) | operator tools (local) | OPEN: on-site runs stay with the operator |

Rule for the reconciliation: measure first, merge second. A public
copy must never become a second truth; on deviation the verified
codebase applies, not the more convenient version.

## 7. What "MAX BEST" means here

MAX BEST is the working and assessment standard (see
docs/V91-MAX-BEST-GELUEBNIS.md,
docs/V91-MAX-BEST-MATHEMATISCHER-KERN.md, docs/V91-WELTBERICHT-REGELN.md),
not an institution, not a certification and not a promise. That work
steps in this project are produced under this standard means: to the
best of knowledge and conscience, with check status and without
invented successes. It does NOT mean that results are independently
confirmed.

## 8. Next publicly feasible steps

- Make further components public only by the same pattern: stdlib, no
  secrets, test, limit stated in the document.
- Record register examples from real measurements only when source
  and verification exist (today: NICHT_VERFUEGBAR).
- An external anchor (head hash per register version) as the next
  step, if third parties are to observe the chain independently.

## 9. Self-binding

This edition claims no effect, no certification, no operational
readiness and no completeness. It does not close the key gap, it names
it. Whoever needs more than tamper-evident needs key management,
identity and revocation - and therefore an operator decision, not
another document.
