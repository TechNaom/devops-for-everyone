# Solution: Incident Statement Classifier

## The four functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_missing_evidence(statements)` | list of statement dicts | Any statement with a blank `evidence` field, regardless of its label — an unsupported claim isn't analysis. |
| `find_trigger_only_root_causes(statements)` | list of statement dicts | A `root_cause`-labeled claim that mentions a trigger phrase (traffic, the flash sale) but names no actual mechanism (a metric, threshold, resource, mismatch). |
| `find_mislabeled_contributing_or_symptom(statements)` | list of statement dicts | A `root_cause`-labeled claim that's actually describing a symptom (error rates, dashboards) or a contributing factor (missing alerting, missing pre-warming). |
| `audit_statements(statements)` | `{"missing_evidence": [...], "trigger_only_root_causes": [...], "mislabeled_contributing_or_symptom": [...]}` | A thin combinator — no logic of its own. |

## Sample output

```
$ python incident_classifier.py candidate_statements.json
Incident statement audit: halcyon-retail flash-sale autoscaling failure

Statements with missing evidence (1):
============================================================
  [s7/trainee-g] "It just seemed like a lot of traffic all at once."

Trigger-only claims mislabeled as root_cause (2):
============================================================
  [s1/trainee-a] "The outage happened because a flash sale caused a huge traffic spike."
  [s7/trainee-g] "It just seemed like a lot of traffic all at once."

Symptoms/contributing factors mislabeled as root_cause (3):
============================================================
  [s3/trainee-c] "There was no GPU-memory alert configured at any threshold, so nobody could intervene manually before the OOM."
  [s4/trainee-d] "5xx errors spiked and served-recommendation rate collapsed starting at 11:14 AM."
  [s5/trainee-e] "There was no pre-warmed capacity buffer for a scheduled, known-in-advance sale."

Audit verdict
============================================================
Total flagged statements (across all checks): 6
```

## Why each flagged case is flagged, and why the clean ones aren't

- **`s1` and `s7`** both restate the trigger ("a flash sale," "a lot of traffic") without naming a mechanism — no metric, no threshold, no resource named. `s7` is doubly flagged: it also has no evidence field at all, which is a second, independent problem, not the same one counted twice.
- **`s2` and `s8`** are the actual root cause, correctly labeled: both name the specific mechanism (CPU-vs-GPU-memory metric mismatch, KV-cache footprint growing independent of compute utilization) rather than just citing that traffic went up.
- **`s3` and `s5`** are real, true statements about the incident, correctly *supported* by evidence — but they describe contributing factors (missing alerting, missing pre-warming), not the mechanical reason the failure happened. Labeling them `root_cause` instead of `contributing_factor` is exactly the conflation this chapter's Sub-topic 1 warns about: each one made the incident worse or slower to catch, but neither one is why the autoscaler failed to scale out in the first place.
- **`s4`** describes what a dashboard showed — the symptom — not why it happened. A symptom dressed up as a root cause is a common interview mistake: it sounds like an explanation because it's concrete and specific, but it never actually answers "why."
- **`s6`** is correctly labeled `contributing_factor` already, so it's never evaluated by the root-cause checks at all (both checks only look at statements labeled `root_cause`) — it's clean by construction, not by accident.

## Why this is the whole point of the exercise

- **A trigger-only claim can still be true and well-evidenced** — `s1`'s evidence (a real timestamp and multiplier) is solid, but true-and-evidenced isn't the same as being a root cause. The trigger check exists specifically to catch this, independent of whether evidence exists.
- **Contributing factors are real findings, not lesser ones** — `s3` and `s5` shouldn't be discarded, they should be *relabeled*. The fix in this chapter's Sub-topic 4 addresses exactly these two gaps (a GPU-memory alert, a pre-warm step) even though neither one is the root cause.
- **The three checks are independent on purpose**, exactly like Session 12.1's registry auditor and this session's own case study — `s7` trips two checks at once, and the report doesn't stop after the first hit.

## Verifying this script and its data

```
python -m py_compile incident_classifier.py
python incident_classifier.py candidate_statements.json
python -c "import json; json.load(open('candidate_statements.json'))"
```

All three commands were run against this solution with no errors.
