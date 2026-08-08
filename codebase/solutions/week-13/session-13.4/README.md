# Solution: Freshness and Attribution Auditor

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_stale_indexes(readings, as_of)` | list of reading dicts | An index with a non-null `last_updated` more than its own `threshold_hours` before `as_of`. |
| `find_missing_freshness_data(readings)` | list of reading dicts | An index with `last_updated: null` — never built or never recorded, a more severe problem than "stale." |
| `find_unattributed_usage_rows(usage_log)` | list of usage-log rows | A row whose `team` field is `""` or the literal string `"unknown"`. |
| `audit_platform(readings, as_of, usage_log)` | `{"stale_indexes": [...], "missing_freshness_data": [...], "unattributed_usage_rows": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python freshness_and_attribution_auditor.py freshness_readings.json usage_log.json
corvus-desk M3 audit -- as of 2026-08-07T09:00:00

Stale indexes (1):
============================================================
  [corvus-ticket-history-index] last_updated=2026-08-05T22:30:00 threshold_hours=26

Indexes with missing freshness data (1):
============================================================
  [corvus-kb-mirror-index] last_updated=None -- never recorded

Unattributed usage-log rows (2):
============================================================
  [req-004] team='' tokens=2205
  [req-006] team='unknown' tokens=640

Audit verdict
============================================================
Cost-attribution rate: 75.0% (M3 requires exactly 100%)
Total flagged issues: 4
```

## Why each flagged case is flagged, and why the clean ones aren't

- **`corvus-ticket-history-index`** last updated 2026-08-05T22:30:00, roughly 34.5 hours before the 2026-08-07T09:00:00 audit time — past its own 26-hour threshold. This is the exact shape of meridian-health's undetected staleness, just caught by the check instead of by a physician's memory.
- **`corvus-retrieval-index`** and **`corvus-faq-index`** are clean: both were updated well inside their respective thresholds (roughly 4h50m against a 26h threshold, and 4h against a 12h threshold).
- **`corvus-kb-mirror-index`** has `last_updated: null` — it isn't "extremely stale," it's a fundamentally different problem: an index with no recorded freshness at all can't even be measured against a threshold. Flagging this separately from staleness mirrors Session 12.1's registry auditor treating a missing `training_run_id` as distinct from a stale `last_validated_date`.
- **`req-004`** (`team: ""`) and **`req-006`** (`team: "unknown"`) are both unattributed — an empty string and the literal string `"unknown"` are two different ways of expressing the same underlying gap, and the check treats them identically.
- **The other six usage-log rows** all carry a real team name and are clean, giving a 75% attribution rate overall — well short of M3's hard 100% bar.

## Why this is the whole point of the exercise

- **"Stale" and "missing" are different problems with different fixes.** A stale index needs its reindex job investigated; a missing-data index needs freshness tracking built for it in the first place — collapsing them into one "not fresh enough" bucket would lose the information needed to actually fix either one.
- **A blank string and `"unknown"` are the same failure wearing two different masks.** Checking only for blank strings, or only for the literal word "unknown," would silently pass over half of this exercise's actual gap.
- **75% attribution isn't "close enough."** M3's bar is a hard 100% — this script reports the actual rate precisely so nobody can round "75%" up to "basically done."

## Verifying this script and its data

```
python -m py_compile freshness_and_attribution_auditor.py
python freshness_and_attribution_auditor.py freshness_readings.json usage_log.json
python -c "import json; json.load(open('freshness_readings.json')); json.load(open('usage_log.json'))"
```

All three commands were run against this solution with no errors.
