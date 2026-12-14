# V91 Read-only news feed adapter

Status: [IMPLEMENTIERT] + [CI-GEPRUEFT] on main.
PR #813 is merged as commit 33d0d0b99746e85ba5ef0ae776b4139292bfb25c.
The exact PR head 73fba4f117244f8dceef41402a1e3460a6059417 passed all
three workflows (Disarmament CI, Governance CI, Audit Pipeline). The merge
commit also passed all three workflows. This verifies the tested repository
change, not a live feed or a running service.


## Purpose

`controller/feed_reader_readonly.py` retrieves RSS 2.x and Atom entries from
explicitly configured HTTPS feeds. It produces source-linked, hashed,
unreviewed candidates. It does not create monitor messages, infer event dates,
assign V91 categories or MAX-BEST statuses, verify the truth of article claims,
or decide whether an event is a gain or a loss.

The existing `controller/welt_friedens_monitor.py` remains network-free and
unchanged. Human or separately authorized agent review is required before
candidate information can be transformed into the monitor's required input
schema. A feed's category hint is metadata only and is never copied into a
monitor category.

## Safety and data handling

- HTTPS only; host must be in `ALLOWED_FEED_HOSTS`.
- Redirects are disabled; no redirect target is followed.
- Per-request timeout, item-count limit and 1 MB response limit.
- DTD and entity declarations are rejected.
- Only RSS/Atom entries with a title and HTTPS article link are retained.
- SHA-256 covers the exact title, link and original publication-date text.
  This is an integrity fingerprint, not proof that the content is true.
- Network errors and invalid feed configuration fail closed with no entries.
- No file writes, database writes, scheduling, daemon, or control actions.

## Running and reviewing

Run the focused tests:

```sh
pytest tests/test_feed_reader_readonly.py -v
```

The adapter accepts an explicit list of feed configurations through
`collect_monitor_snapshot(feeds=[...])`. No default feed list is configured.
A source must be reviewed and its exact HTTPS URL added by an operator; the
host allowlist must also be reviewed before a new domain is added.

Output states are intentionally distinct:

- `VERFUEGBAR_READONLY`: the endpoint returned a parseable feed.
- `KANDIDATEN_NICHT_BEWERTET`: entries were retrieved, but no claim has
  been fact-checked or classified.
- `NICHT_VERFUEGBAR` / `NICHT_GEPRUEFT`: no usable feed evidence exists.

The adapter does not directly invoke `wertet_weltmonitor` or
`wertet_friedensmonitor`. This separation preserves the monitor's
existing contract and prevents a headline from becoming a GREEN/BELEGT
message automatically.

## Boundaries

The nine adapter tests ran successfully in the PR CI. They prove parser
and error-path behavior under the test conditions only. They do not prove
that a live provider is reachable, that a feed is licensed for reuse, that an
article is accurate, or that a recurring news service is operating. No feed
endpoint has been configured or live-tested. No scheduler, daemon, or
recurring run is configured.
