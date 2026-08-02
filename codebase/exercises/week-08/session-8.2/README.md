# Exercise: Deployment Strategy Simulator

**Session:** 8.2 — Deployment Strategies
**Format:** Self-paced, stdlib-only Python — no cluster, cloud account, or load balancer needed.

## The idea

Session 8.1 ended with CD deciding an artifact is ready to release. This
chapter asks the next question: **how does traffic actually move from the
old version to the new one?** This exercise has you implement the core
step-generation logic for the three strategies the lesson covers —
**rolling**, **blue-green**, and **canary** — so you can see, concretely,
what each one trades off between blast radius, infrastructure cost, and
rollback speed, instead of just reading the definitions.

## Files

- `deploy_strategy_sim.py` — the script you'll complete. It loads CLI
  arguments (or a named profile), applies the strategy logic, and prints a
  step-by-step report. Three `TODO` functions are left for you to fill in;
  argument parsing and report printing are done for you.
- `service_profiles.json` — three example services with a strategy, a
  fleet size, and a step count already chosen, so you can run the
  simulator against realistic-ish scenarios instead of only bare numbers.

## Your task

Open `deploy_strategy_sim.py` and complete the three `TODO` functions:

1. `generate_rolling_steps(total_instances, num_steps)` — split the fleet
   into `num_steps` batches and replace one batch with `"NEW"` at a time,
   returning the full instance-state list (`"OLD"`/`"NEW"`) at every step,
   starting from step 0 (all old).
2. `generate_blue_green_steps(total_instances)` — return the 3 fixed
   phases of a blue-green cutover (provision, cutover, teardown), each
   with a blue count, a green count, a traffic percentage, and an
   infrastructure cost multiplier.
3. `generate_canary_steps(total_instances, num_steps)` — ramp the
   percentage of traffic sent to the new version on a quadratic curve
   (small first step, faster growth later), forcing the final step to
   exactly 100%.

Once all three are implemented, running any of the commands below should
print a full step-by-step report — no stack traces.

```
python deploy_strategy_sim.py rolling 10 5
python deploy_strategy_sim.py blue-green 6
python deploy_strategy_sim.py canary 20 4
python deploy_strategy_sim.py --profile model-serving-gpu
```

## Sample output (from the reference solution)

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
```

Notice every step except the first and last has *some* instances OLD and
*some* NEW — that mixed-version window, not the lack of doubled
infrastructure, is the core risk this strategy carries.

```
$ python deploy_strategy_sim.py blue-green 6
Strategy: BLUE-GREEN  |  6 instances per environment
============================================================
provision (green warming up)     blue=  6  green=  6  traffic->new=  0%  infra_cost=2.0x
cutover (instant switch)         blue=  6  green=  6  traffic->new=100%  infra_cost=2.0x
teardown (blue released)         blue=  0  green=  6  traffic->new=100%  infra_cost=1.0x
```

Notice `infra_cost` is `2.0x` for both the provision and cutover phases —
for a GPU-backed model-serving fleet that's not a minor line item, it's
double the GPU allocation, which is expensive and often quota-constrained
(Session 7.5).

```
$ python deploy_strategy_sim.py canary 20 4
Strategy: CANARY  |  20 instances  |  4 steps
============================================================
Step 1:   6% new  [##............................]  (old=19, new=1)  <-- watch metrics before advancing
Step 2:  25% new  [########......................]  (old=15, new=5)  <-- watch metrics before advancing
Step 3:  56% new  [################..............]  (old=9, new=11)  <-- watch metrics before advancing
Step 4: 100% new  [##############################]  (old=0, new=20)  <-- watch metrics before advancing
```

Notice how small step 1 is compared to step 3 — that quadratic ramp is
deliberate: it keeps the blast radius small at the start, when confidence
is lowest, and accelerates only once earlier steps have already been
watched and trusted.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-08/session-8.2/`](../../solutions/week-08/session-8.2/)
— run the reference `deploy_strategy_sim.py` against the same arguments
and confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile deploy_strategy_sim.py
python deploy_strategy_sim.py rolling 10 5
python deploy_strategy_sim.py blue-green 6
python deploy_strategy_sim.py canary 20 4
python deploy_strategy_sim.py --profile model-serving-gpu
python deploy_strategy_sim.py --profile checkout-service
python deploy_strategy_sim.py --profile web-api
```

The first command should produce no output (syntactically valid). The
rest should each print a full step-by-step report, once your three
`TODO`s are implemented — no stack traces.
