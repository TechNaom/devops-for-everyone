# Solution: On-Call Escalation & Runbook-Match Simulator

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `should_escalate(incident, response_time_limit_minutes)` | `(should_have_escalated, actually_escalated)` | `should_have_escalated` is `True` if the primary never acknowledged (`primary_acknowledged_at is None`) or acknowledged later than the rotation's minute threshold. `actually_escalated` is simply whether `secondary_paged_at` is set — the two are computed independently so a mismatch between them is visible as a gap. |
| `check_runbook(incident_type, runbooks)` | `(exists, message)` | A direct dictionary lookup against `runbooks["runbooks"]`. No runbook for the incident type means the on-call engineer was improvising a procedure live, for the first time, during the incident — exactly the failure mode Part 2 of the lesson describes. |
| `time_to_mitigation_minutes(incident)` | Minutes as a float, rounded to 1 decimal | `mitigated_at - alert_fired_at`, converted from a `timedelta` to minutes. This is the real end-to-end cost of the incident, regardless of how clean or messy the process behind it was. |

## Sample input / output

Given this repo's `oncall_schedule.json` (two rotations, 5-minute response
limits), `incident_events.json` (four simulated incidents), and
`runbooks.json` (three of four incident types have a documented runbook):

```
$ python incident_report.py oncall_schedule.json incident_events.json runbooks.json
Incident Response Quality Report
=================================

INC-1201 -- elevated-error-rate (platform-primary)
  Time to mitigation: 17.0 min
  Runbook:            runbook available: runbooks/elevated-error-rate.md
  Escalation:          not needed -- primary acknowledged within window

INC-1202 -- model-quality-regression (ml-serving)
  Time to mitigation: 31.0 min
  Runbook:            no runbook -- improvising
  Escalation:          correctly escalated to secondary

INC-1203 -- high-latency (platform-primary)
  Time to mitigation: 22.0 min
  Runbook:            runbook available: runbooks/high-latency.md
  Escalation:          not needed -- primary acknowledged within window

INC-1204 -- database-lock (ml-serving)
  Time to mitigation: 25.0 min
  Runbook:            runbook available: runbooks/database-lock.md
  Escalation:          SHOULD have escalated -- did not (GAP)

=================================
Process gaps found: 2
  - INC-1202: no runbook for 'model-quality-regression' -- on-call improvised
  - INC-1204: primary breached the 5-minute response window but escalation to the secondary never happened
```

## Why each incident comes out the way it does

- **INC-1201, elevated-error-rate — clean.** The primary acknowledged 2.5
  minutes after being paged, well within the 5-minute limit, so no
  escalation was needed and none happened. A runbook exists for this
  incident type. Nothing here is a process gap — this is what "the on-call
  system worked the way policy says it should" actually looks like.
- **INC-1202, model-quality-regression — a real escalation trigger, and a
  real runbook gap.** The primary never acknowledged at all
  (`primary_acknowledged_at: null`), so escalation to the secondary was the
  correct call, and it happened five minutes after paging — this is
  escalation working correctly, not a failure. But `model-quality-regression`
  has no entry in `runbooks.json` at all, so whoever responded (the
  secondary, in this case) was improvising a procedure for a genuinely novel
  incident type with nothing written down in advance — precisely the "no
  runbook" gap Part 2 of the lesson describes.
- **INC-1203, high-latency — clean**, same shape as INC-1201: fast
  acknowledgment, no escalation needed, runbook exists.
- **INC-1204, database-lock — a real process gap.** The primary
  acknowledged, but 9 minutes after being paged — a real breach of the
  5-minute policy limit. `should_escalate` correctly flags this as
  "should have escalated," but `secondary_paged_at` is `null`: nobody
  actually paged the secondary. This incident got mitigated in the end (25
  minutes total), but "it got fixed eventually" and "the process worked the
  way policy says it should" are different claims — this is exactly the gap
  a report like this is built to surface, the same way a game day surfaces
  a stale escalation path before it costs real minutes during a real
  outage.

Notice that `should_have_escalated` and `actually_escalated` are computed
completely independently in `should_escalate` — the function doesn't know
or care what "should" happen when it computes what "actually" happened.
That independence is what makes a mismatch (INC-1204) detectable at all; a
function that derived one from the other could never catch policy drift
between the two.

## Verifying this script and its data

```
python -m py_compile incident_report.py
python incident_report.py oncall_schedule.json incident_events.json runbooks.json
```

Both commands were run against this solution to produce the output above
verbatim.
