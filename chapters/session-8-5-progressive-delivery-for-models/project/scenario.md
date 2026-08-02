# Scenario: A Progressive-Delivery Policy for `support-llm-v3`

A team is about to roll out `support-llm-v3`, a new fine-tuned checkpoint
for their customer-support chat product, replacing the currently-serving
model. They have the Core exercise's `ramp_decider.py` — it takes a
canary step's metrics and decides `PROMOTE`, `HOLD`, or `ROLLBACK` — but
that script only ever looks at three things: a step's sample size, its
aggregate eval score, and its aggregate negative-feedback rate versus
baseline. It has no concept of a **shadow-testing phase** before the
canary starts at all, no concept of **segmented or stratified** metrics
(only one blended number per step), and no concept of **how long to wait**
at a step whose sample size just isn't growing fast enough to ever clear
the minimum.

This scenario hands you two real situations `ramp_decider.py` already
handles or already misses, and asks you to design the policy around it —
not new code, a written progressive-delivery plan covering shadow-test
duration, canary steps and their thresholds, rollback triggers, and
minimum sample sizes.

## Scenario A: The false-positive-prone small sample

`support-llm-v3` has just been promoted from shadow testing into its first
real canary step — 10% of traffic, 55 requests collected so far. The
numbers already look bad: an eval score of 0.80 against a floor of 0.85,
and a 9.0% negative-feedback rate against a 4.0% baseline — nearly triple.
Run `ramp_decider.py` yourself against
[`scenario-a-small-sample.json`](scenario-a-small-sample.json):

```
python ramp_decider.py scenario-a-small-sample.json
```

It comes back `HOLD`, not `ROLLBACK` — correctly, per Session 8.5's whole
point: 55 requests isn't enough to trust those numbers yet, in either
direction. But `ramp_decider.py` doesn't say anything about **how long**
to hold, or what should happen if traffic to this step stays this low for
days because 10% of this product's overall volume just isn't very much in
absolute terms. That's a policy question the script was never built to
answer.

## Scenario B: The subtle regression the aggregate number hides

`support-llm-v3`'s canary has advanced to 25% of traffic, 4,000 requests —
comfortably past the sample-size floor. Run `ramp_decider.py` against
[`scenario-b-subcategory-regression.json`](scenario-b-subcategory-regression.json):

```
python ramp_decider.py scenario-b-subcategory-regression.json
```

It comes back `PROMOTE` — an aggregate eval score of 0.92 (well above the
0.85 floor) and a negative-feedback rate only half a point above baseline.
By every number the script reads, this canary is healthy. But open the
JSON file itself and look at the `_segment_breakdown_not_read_by_ramp_decider_py`
block (included for you to read, not for the script — it never touches
that key): non-English queries made up only 3% of this step's traffic, and
on just those requests, the eval score was **0.61** — a severe regression,
invisible in the blended aggregate number because 97% of the sample was
English queries where the model performed well. This is a direct
continuation of this session's "Shadow Testing Looked Great" story — the
same category of problem, at a different stage of the rollout, still
invisible to a checker that only ever sees one blended number per step.

## Core path vs. Pro path in this session

The Core-path takeaway: given a step's sample size, eval score, and
negative-feedback rate against fixed thresholds, `PROMOTE` / `HOLD` /
`ROLLBACK` is a mechanical decision. The Pro-path judgment: a real
progressive-delivery policy has to decide what happens *before* the first
canary step (shadow-test duration and what it should check), what counts
as "enough" sample size and how long to wait past it, and — the hardest
part — whether a single blended metric per step is ever sufficient for a
model serving a genuinely diverse population of users, or whether the
policy itself needs to require stratified metrics before a checker like
`ramp_decider.py` can be trusted at all.
