# Exercise: On-Call Escalation & Runbook-Match Simulator

**Session:** 10.5 — Incident Response & Chaos Engineering
**Format:** Self-paced, stdlib-only Python — no real paging system or chaos-engineering tooling needed.

## The idea

This chapter argues that a fast alert only produces a fast, well-run
response if the on-call system underneath it actually works the way policy
says it should — a clear escalation path, a runbook for the failure mode,
and a real accounting of how long mitigation actually took. This exercise
has you build a small report that checks a simulated incident timeline
against on-call policy, and flags **process gaps**, not just what happened —
whether escalation should have triggered and didn't, and whether a runbook
existed for the incident type at all.

## Files

- `oncall_schedule.json` — two rotations (`platform-primary`, `ml-serving`),
  each with a primary, a secondary, and a response-time-limit in minutes.
- `incident_events.json` — four simulated incidents, each with an alert
  time, a primary page/ack time, an optional secondary page/ack time, and a
  mitigation time.
- `runbooks.json` — which incident types have a documented runbook.
- `incident_report.py` — the script you'll complete. Three `TODO` functions
  are left for you; loading, parsing, and report printing are done for you.

## Your task

Open `incident_report.py` and complete the three `TODO` functions:

1. `should_escalate(incident, response_time_limit_minutes)` — return
   `(should_have_escalated, actually_escalated)`. Escalation *should* have
   happened if the primary never acknowledged, or acknowledged later than
   the rotation's response-time limit. It *actually* happened if
   `secondary_paged_at` is set.
2. `check_runbook(incident_type, runbooks)` — return `(exists, message)`:
   whether a runbook is documented for this incident type, with a
   `"no runbook -- improvising"` message when it isn't.
3. `time_to_mitigation_minutes(incident)` — return the total minutes from
   `alert_fired_at` to `mitigated_at`.

Once all three are implemented, running:

```
python incident_report.py oncall_schedule.json incident_events.json runbooks.json
```

should print a full incident-response quality report, with a "Process gaps
found" summary at the bottom.

## Sample output (from the reference solution)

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

Notice INC-1202 (a real escalation trigger — the primary never
acknowledged, so paging the secondary was the correct call) and INC-1204 (a
real process gap — the primary took 9 minutes to acknowledge against a
5-minute policy limit, which should have triggered escalation, but nobody
paged the secondary). Both incidents eventually got mitigated, but "it got
fixed eventually" and "the process worked the way policy says it should"
are two different claims — this report is built to tell them apart.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-10/session-10.5/`](../../solutions/week-10/session-10.5/)
— run the reference `incident_report.py` against the same three files and
confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile incident_report.py
python incident_report.py oncall_schedule.json incident_events.json runbooks.json
```

The first command should produce no output (syntactically valid). The
second should print the full report above once your three `TODO`s are
implemented — no stack traces.
