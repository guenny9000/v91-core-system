# V91 read-only feed classifier

**Status:** additive helper, review required  
**Rule version:** 1.0.0

## Purpose

`controller.feed_classifier` adds deterministic descriptive keyword tags to
candidate entries returned by `controller.feed_reader_readonly`. Categories
may overlap: one entry can match peace, infrastructure, nature, humanitarian
and/or conflict terms.

## Explicit composition

```python
from controller.feed_reader_readonly import collect_monitor_snapshot
from controller.feed_classifier import classify_feed_snapshot

raw_snapshot = collect_monitor_snapshot()  # empty input: no network request
classified_snapshot = classify_feed_snapshot(raw_snapshot)
```

A caller that has separately authorized and configured feeds may pass that
feed configuration to `collect_monitor_snapshot(feeds)`. This classifier
does not grant network access or change the reader's existing allowlists.

## Status semantics

- `klassifizierungs_status=KATEGORISIERT`: one or more configured keywords matched.
- `klassifizierungs_status=UNBEKANNT`: no configured keyword matched.
- `inhaltliche_pruefung=NICHT_GEPRUEFT`: always; keyword matches are not fact-checks.
- `keyword_treffer`: exact configured terms that matched, grouped by category.
- `klassifizierungs_regel_version`: version of the deterministic rule set.

The helper preserves every original entry field and does not mutate its input.
Malformed successful snapshots and malformed entries fail closed with
`ValueError`. Unavailable snapshots pass through without fabricated tags.

## Limits

Keyword tagging can miss synonyms, context, negation, sarcasm, translations,
compound words and emerging terminology. A match does not establish that an
event occurred, that a source is reliable, that a statement is true, or that
the event is peaceful or harmful. No priority score or automatic action is
assigned. Human/source review remains separate.

## Safety and scope

The classifier is pure Python: no network, filesystem, process, messaging,
ledger, database or external action. Raw feed fetching, URL allowlists,
redirect policy and the network-free world monitor are unchanged. This is a
classification helper, not a WORM logger or a production monitoring service.
