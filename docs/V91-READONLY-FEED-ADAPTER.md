# V91 Read-only news feed adapter

Status: [IMPLEMENTIERT] + [CI-GEPRUEFT] on main.
PR #813 is merged as commit 33d0d0b99746e85ba5ef0ae776b4139292bfb25c.
The exact PR head 73fba4f117244f8dceef41402a1e3460a6059417 passed all
three workflows (Disarmament CI, Governance CI, Audit Pipeline). The merge
commit also passed all three workflows. The allowlist reflects a read-only
reachability check from 2026-12-14. This adapter is not a running service,
no recurring fetch is configured, and no scheduler or daemon is set up.
This verifies the tested repository change, not a live feed or a running service.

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

- HTTPS only; three-step allowlist (since 2026-12-16): the host must be in
  `ALLOWED_FEED_HOSTS`, the exact URL in `ERLAUBTE_FEED_URLS`, and the fetch
  config field `"zweck"` must match the registered purposes in
  `ERLAUBTE_FEED_ZWECKE` for that exact URL (currently `weltlage` for all
  five feeds). A different path, host, or purpose is refused before any
  network call (fail-closed).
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

The adapter tests ran successfully in the PR CI. They prove parser
and error-path behavior under the test conditions only. They do not prove
that a live provider is reachable, that a feed is licensed for reuse, that an
article is accurate, or that a recurring news service is operating. No feed
endpoint has been configured or live-tested. No scheduler, daemon, or
recurring run is configured.

## Reachability check 2026-12-14 (read only)

Eight hosts were checked once, read only, with timeout and size limits. The
result is a dated snapshot, not a running service.

| Host | Endpoint | Result |
| --- | --- | --- |
| news.un.org | /feed/subscribe/en/news/all/rss.xml | CONTENT_READ: RSS, 20 entries, newest 2026-12-14 17:15Z |
| www.who.int | /rss-feeds/news-english.xml | XML_ANSWER: no 404, content not read |
| www.fao.org | /feeds/fao-newsroom-rss | XML_ANSWER: no 404, content not read |
| www.nasa.gov | /feed/ | XML_ANSWER: no 404, content not read |
| www.noaa.gov | /news-release/feed | XML_ANSWER: no 404, content not read |
| www.unep.org | /rss.xml | HTTP 404 |
| www.iea.org | /news | IP recognition / login wall, no feed endpoint proven |
| www.dwd.de | /DE/service/rss/rss_node.html | automated access refused |

Consequences encoded in the module:

- Allowed: the five endpoints above. Only news.un.org was read as content.
- Removed from the automatic allowlist: www.unep.org, www.iea.org, www.dwd.de.
- Kept visible, refused before any network call:
  `BETREIBER_ZIELE_UNBESTAETIGT`.
- Automatic fetching no longer trusts a host alone. The exact URL decides.

Tool limit, named openly: the web fetcher used for this check cannot read
`application/rss+xml` as text, and the execution environment has no outbound
network. XML_ANSWER therefore means "the host answered, and not with 404",
never "a valid RSS/Atom document was parsed". No parser has seen a live feed.

## Still open after this change

- Whether each outlet's terms allow reuse of its feed content.
- Whether the four XML answers are schema-conformant RSS 2.x or Atom.
- Schedule, service start and the resulting monitoring loop.
  WIRKUNG AUSSEN remains UNKNOWN.
