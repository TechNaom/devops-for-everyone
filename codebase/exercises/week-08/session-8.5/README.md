# Exercise: Canary Ramp-Up Decider

**Session:** 8.5 — Progressive Delivery for Models
**Format:** Self-paced, stdlib-only Python — no real traffic router or eval pipeline needed.

## The idea

Session 8.1's `release_gate.py` decided whether a single artifact should ship
to a single environment, once. This exercise picks up a step later: a new
model version is already mid-canary, moving through a traffic ramp (5% ->
25% -> 100%), and at each step you have real metrics for that step's
traffic slice — how many requests it actually saw, an automated eval score
computed on its outputs, and a negative-feedback rate (thumbs-down /
regeneration rate) compared to whatever's currently serving the rest of
traffic. Your job is to complete a small Python script that decides, **for
each step**, whether to **PROMOTE** (advance to the next traffic
percentage), **HOLD** (not enough data yet — stay put), or **ROLLBACK**
(the metrics breached a threshold, on a sample large enough to trust) —
with a clear reason.

The core lesson this exercise is built to make concrete: a model can be
"working" — 200 responses, normal latency — while quietly getting worse,
so the rollback trigger can't just be an infrastructure health check. And a
tiny sample can't be trusted either way, whether it happens to look good or
bad — a 2% canary slice with only 40 requests can't reliably tell a real
regression apart from noise.

## Files

- `canary_metrics.json` — one model version's ramp: a `baseline` (the
  currently-serving version's own eval score and negative-feedback rate),
  `thresholds` (minimum sample size, eval score floor, max allowed
  negative-feedback rate delta vs. baseline), and a list of `steps` in the
  order they happened.
- `ramp_decider.py` — the script you'll complete. It loads the file,
  applies the ramp-decision logic per step, and prints a full report.
  Three `TODO` functions are left for you to fill in; loading, the report
  loop, and formatting are done for you.

## Your task

Open `ramp_decider.py` and complete the three `TODO` functions:

1. `check_sample_size(step, thresholds)` — return `None` if the step's
   sample size is large enough to trust, or a reason string if it's too
   small to act on either way.
2. `check_quality_metrics(step, baseline, thresholds)` — return a list of
   reason strings for every quality metric that breached its threshold
   (eval score below the floor, or negative-feedback rate too far above
   baseline). Assumes the sample is already adequate — that's what TODO 1
   is for.
3. `decide_step(step, baseline, thresholds)` — combine the two checks
   above into one `(decision, reasons)` result: `HOLD` if the sample is too
   small (checked first — an inadequate sample means the quality numbers
   aren't trustworthy in either direction), `ROLLBACK` if the sample is
   adequate but a quality metric breached its threshold, `PROMOTE`
   otherwise.

Once all three are implemented, running:

```
python ramp_decider.py canary_metrics.json
```

should print a full step-by-step report, one PROMOTE/HOLD/ROLLBACK
decision per step in the file.

## Sample output (from the reference solution)

The given `canary_metrics.json` walks a `chat-model-v7` canary through three
real moments: an early, healthy 5% step; a just-started 25% step with only
42 requests so far; and a later re-check of that same 25% step once 5,300
requests have accumulated and the regression is now unmistakable —
deliberately one of each outcome, because that's the whole point of the
exercise.

```
$ python ramp_decider.py canary_metrics.json
Canary Ramp-Up Decision Report
===============================
Model version: chat-model-v7
Baseline eval score: 0.91   Baseline negative-feedback rate: 4.0%
Thresholds: min sample size 500, eval score floor 0.85, max negative-feedback delta 2.0%

Step 1 -- 5% traffic
  Sample size: 650 (min required: 500)
  Eval score: 0.90 (floor: 0.85)
  Negative feedback rate: 4.5% (baseline 4.0%, max delta +2.0%)
  Decision: PROMOTE
  Reasons: sample size adequate; eval score and feedback rate within thresholds -- advance to next traffic step.

Step 2 -- 25% traffic
  Sample size: 42 (min required: 500)
  Eval score: 0.83 (floor: 0.85)
  Negative feedback rate: 7.0% (baseline 4.0%, max delta +2.0%)
  Decision: HOLD
  Reasons:
    - sample size 42 is below the minimum 500 needed to trust this step's metrics yet -- hold at current traffic until more data arrives

Step 3 -- 25% traffic
  Sample size: 5300 (min required: 500)
  Eval score: 0.79 (floor: 0.85)
  Negative feedback rate: 9.5% (baseline 4.0%, max delta +2.0%)
  Decision: ROLLBACK
  Reasons:
    - eval score 0.79 is below the floor of 0.85
    - negative feedback rate 9.5% exceeds baseline 4.0% by more than the allowed 2.0% delta

Ramp halted: a ROLLBACK step means later steps in this file (if any) never actually happened -- they're historical/what-if data only.
```

Notice step 2's raw numbers (eval 0.83, feedback 7.0%) already look bad by
eye — below the floor, well above baseline — but the decision is `HOLD`,
not `ROLLBACK`, because 42 requests isn't enough to trust that reading yet.
Step 3 shows the same traffic percentage later, once the sample caught up:
the same-looking bad numbers now trigger a real `ROLLBACK`, because there's
finally enough data to act on them. That distinction — same-looking metrics,
different decision, purely because of sample size — is the exercise's
actual point.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-08/session-8.5/`](../../solutions/week-08/session-8.5/)
— run the reference `ramp_decider.py` against the same file and confirm
your output matches.

## Verifying it actually runs

```
python -m py_compile ramp_decider.py
python ramp_decider.py canary_metrics.json
```

The first command should produce no output (syntactically valid). The
second should print the full three-step report above once your three
`TODO`s are implemented — no stack traces.
