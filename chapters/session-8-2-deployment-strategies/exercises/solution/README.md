# Solution: Deployment Strategy Simulator

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `generate_rolling_steps(total_instances, num_steps)` | A list of step dicts, from step 0 (all `"OLD"`) through step `num_steps` (all `"NEW"`) | Splits `total_instances` into `num_steps` batches as evenly as possible (`divmod`, remainder to the earlier batches), then converts one more batch of instances to `"NEW"` at each step, recording the full instance-state list every time. |
| `generate_blue_green_steps(total_instances)` | A fixed list of 3 phase dicts: provision, cutover, teardown | Provision and cutover both cost `2.0x` (blue and green both fully provisioned) — only traffic changes between them, from `0%` to `100%` new, instantly. Teardown drops blue to `0` and cost back to `1.0x`. |
| `generate_canary_steps(total_instances, num_steps)` | A list of step dicts with `pct_new`, `new_count`, `old_count` | Percentage ramps on `round(100 * i^2 / num_steps^2)` — a quadratic curve, not linear — clamped to `[1, 99]` for every step except the last, which is always forced to exactly `100`. |

## Sample input / output

Given a 10-instance fleet and 5 steps, rolling shows the mixed-version
window explicitly:

```
$ python deploy_strategy_sim.py rolling 10 5
Strategy: ROLLING  |  10 instances  |  5 steps
============================================================
Step 0: [OLD OLD OLD OLD OLD OLD OLD OLD OLD OLD]  (old=10, new=0)
Step 1: [NEW NEW OLD OLD OLD OLD OLD OLD OLD OLD]  (old=8, new=2) <-- OLD and NEW serving simultaneously
Step 2: [NEW NEW NEW NEW OLD OLD OLD OLD OLD OLD]  (old=6, new=4) <-- OLD and NEW serving simultaneously
Step 3: [NEW NEW NEW NEW NEW NEW OLD OLD OLD OLD]  (old=4, new=6) <-- OLD and NEW serving simultaneously
Step 4: [NEW NEW NEW NEW NEW NEW NEW NEW OLD OLD]  (old=2, new=8) <-- OLD and NEW serving simultaneously
Step 5: [NEW NEW NEW NEW NEW NEW NEW NEW NEW NEW]  (old=0, new=10)

Trade-off: no doubled infrastructure (pods replaced in place), but
there is a window -- every step above except the first and last --
where OLD and NEW are both serving traffic at once, and rollback
is not instant: reverting also happens pod by pod.
```

A 6-instance blue-green cutover makes the doubled-cost window explicit
instead of implicit:

```
$ python deploy_strategy_sim.py blue-green 6
Strategy: BLUE-GREEN  |  6 instances per environment
============================================================
provision (green warming up)     blue=  6  green=  6  traffic->new=  0%  infra_cost=2.0x
cutover (instant switch)         blue=  6  green=  6  traffic->new=100%  infra_cost=2.0x
teardown (blue released)         blue=  0  green=  6  traffic->new=100%  infra_cost=1.0x

Trade-off: zero mixed-version window and instant rollback (switch
back to blue), but infrastructure cost doubles during the
provision/cutover phases -- for GPU-backed model serving, that's
2x GPU allocation, expensive and quota-constrained, plus warm-up
time for green before cutover can even happen.
```

A 20-instance canary over 4 steps shows the quadratic ramp:

```
$ python deploy_strategy_sim.py canary 20 4
Strategy: CANARY  |  20 instances  |  4 steps
============================================================
Step 1:   6% new  [##............................]  (old=19, new=1)  <-- watch metrics before advancing
Step 2:  25% new  [########......................]  (old=15, new=5)  <-- watch metrics before advancing
Step 3:  56% new  [################..............]  (old=9, new=11)  <-- watch metrics before advancing
Step 4: 100% new  [##############################]  (old=0, new=20)  <-- watch metrics before advancing

Trade-off: smallest blast radius of the three -- a bad version
only ever reaches a small slice of traffic before it's caught --
but it needs real traffic-splitting infrastructure and, critically,
good metrics between steps. Without a real signal to decide
'advance or roll back', canary is just a slower rolling deployment
with extra steps and false confidence.
```

And the `model-serving-gpu` profile (8 GPU-backed instances, canary,
4 steps) — this is the profile the lesson's "worked scenario" and Part 4
argue for directly:

```
$ python deploy_strategy_sim.py --profile model-serving-gpu
Profile: model-serving-gpu -- GPU-backed model-serving fleet, 8 instances -- canary is the natural fit: small blast radius without doubling scarce GPU quota.

Strategy: CANARY  |  8 instances  |  4 steps
============================================================
Step 1:   6% new  [..............................]  (old=8, new=0)  <-- watch metrics before advancing
Step 2:  25% new  [########......................]  (old=6, new=2)  <-- watch metrics before advancing
Step 3:  56% new  [###############...............]  (old=4, new=4)  <-- watch metrics before advancing
Step 4: 100% new  [##############################]  (old=0, new=8)  <-- watch metrics before advancing
```

Notice step 1 rounds down to `new=0` here even though `pct_new` shows
`6%` — with only 8 instances, `round(8 * 6 / 100)` is `round(0.48)`, which
rounds to `0`. That's not a bug; it's a genuine artifact of small integer
fleets: a canary's *traffic-split percentage* and its *instance count* are
not the same thing once the fleet is small, and a real traffic-splitter
(a service-mesh weighted route, not a per-instance assignment) would
still route roughly 6% of *requests* to the existing 8 old instances'
sibling deployment rather than needing a fractional instance at all. Worth
noticing, not worth over-engineering around for this exercise.

## Why each strategy's trade-off shows up the way it does

- **Rolling never doubles infrastructure** — `generate_rolling_steps`
  never creates more than `total_instances` entries at any step, because
  instances are replaced in place, not added alongside. The cost of that
  efficiency is visible directly in the printed report: every intermediate
  step's `mixed` flag fires, because some instances are always `"OLD"`
  while others are already `"NEW"` — exactly the risk Sub-topic 1 argues
  is dangerous when two versions aren't compatible (a schema change, or a
  model that answers the same conversation differently depending on which
  instance handles which request).
- **Blue-green's `infra_cost_multiplier` is `2.0` for two full phases, not
  an instant** — this is the point of returning it as an explicit field
  rather than folding it into a comment. A learner can see directly that
  the 2x cost isn't a brief blip during cutover; it persists through the
  entire provision-and-warm-up phase too, before a single request has even
  moved.
- **Canary's quadratic ramp is a deliberate design choice, not an
  arbitrary one** — a linear ramp (25%, 50%, 75%, 100%) would expose 25%
  of traffic to an unproven version on the very first step. The quadratic
  curve keeps the first step small (in the `total_instances=20` example,
  only 6%) and only accelerates once step 1 and step 2 have already been
  observed — which is exactly the "watch metrics, then decide" discipline
  the lesson argues canary needs to actually be worth its added
  complexity.

## Verifying this script and its data

```
python -m py_compile deploy_strategy_sim.py
python deploy_strategy_sim.py rolling 10 5
python deploy_strategy_sim.py blue-green 6
python deploy_strategy_sim.py canary 20 4
python deploy_strategy_sim.py --profile model-serving-gpu
python deploy_strategy_sim.py --profile checkout-service
python deploy_strategy_sim.py --profile web-api
```

All seven commands were run against this solution to produce the output
above verbatim.
