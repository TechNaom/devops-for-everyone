# Solution — Session 7.4: State-Locking Simulator

Reference implementation for the exercise at
[`codebase/exercises/week-07/session-7.4/`](../../../exercises/week-07/session-7.4/).
`lock_sim.py` here is the same file with `simulate_locking` fully implemented;
`attempts.json` is the identical dataset.

Run it:

```
python lock_sim.py attempts.json
```

## Real output against this exact `attempts.json`

```
Loaded 10 apply attempts

=== state_key: dev/app ===
  id=3  user=carol    start=   0ms  dur= 20ms  acquired=   0ms  released=  20ms  wait=  0ms  [acquired immediately]
  id=4  user=dave     start=  10ms  dur= 15ms  acquired=  20ms  released=  35ms  wait= 10ms  [blocked, then acquired]
  id=10 user=judy     start=  50ms  dur=  5ms  acquired=  50ms  released=  55ms  wait=  0ms  [acquired immediately]
  would-be collisions without locking: (id 3 vs id 4)

=== state_key: prod/network ===
  id=1  user=alice    start=   0ms  dur= 40ms  acquired=   0ms  released=  40ms  wait=  0ms  [acquired immediately]
  id=2  user=bob      start=   5ms  dur= 30ms  acquired=  40ms  released=  70ms  wait= 35ms  [blocked, then acquired]
  id=9  user=ivan     start=  42ms  dur= 10ms  acquired=  70ms  released=  80ms  wait= 28ms  [blocked, then acquired]
  id=5  user=erin     start=  50ms  dur= 25ms  acquired=  80ms  released= 105ms  wait= 30ms  [blocked, then acquired]
  would-be collisions without locking: (id 1 vs id 2), (id 9 vs id 5)

=== state_key: staging/app ===
  id=6  user=frank    start=   0ms  dur= 10ms  acquired=   0ms  released=  10ms  wait=  0ms  [acquired immediately]
  id=7  user=grace    start=   2ms  dur= 10ms  acquired=  10ms  released=  20ms  wait=  8ms  [blocked, then acquired]
  id=8  user=heidi    start=  25ms  dur=  5ms  acquired=  25ms  released=  30ms  wait=  0ms  [acquired immediately]
  would-be collisions without locking: (id 6 vs id 7)

=== summary ===
  total attempts:              10
  attempts blocked (waited):   5
  total wait time across all:  111ms
  collisions locking prevented: 4
```

## Reading these results

- **`prod/network` is the hottest key**: 4 attempts, 3 of them blocked, 35+28+30 = 93ms of the total 111ms of wait time across the whole dataset. Alice's 40ms apply at t=0 pushes bob to wait 35ms; bob's apply (finishing at t=70) then pushes ivan (who arrived at t=42, well before bob released) to wait 28ms; ivan finishing at t=80 pushes erin to wait 30ms — a chain reaction of four applies queuing on one key.
- **Start order is preserved as acquisition order, even across a queue.** Ivan (starts at 42ms) is processed before erin (starts at 50ms) — and acquires the lock before her (70ms vs. 80ms) — even though neither one could acquire immediately. The simulation always breaks ties by whoever asked for the lock first.
- **Without locking, `prod/network` would have had two separate would-be collisions**: alice/bob (their original windows `[0,40)` and `[5,35)` overlap) and ivan/erin (`[42,52)` and `[50,75)` overlap) — two genuinely different pairs of engineers who would have raced against each other on that one state key if locking didn't exist, not just one.
- **`dev/app` and `staging/app` show a milder version of the same pattern**: one pair of attempts that start close together (and would have collided without locking), plus one attempt that arrives late enough to acquire immediately with nothing else contending.

## Answers to the exercise's own reflection questions

1. **`prod/network` has the most contention** — 4 attempts stacked against it, chaining through 93ms of the dataset's 111ms total wait time, versus `dev/app`'s single 10ms wait and `staging/app`'s single 8ms wait.
2. **Yes, ivan's and erin's original windows overlap** (`[42,52)` vs. `[50,75)`, since `42 < 75` and `50 < 52`) — they'd have collided without locking. With locking, ivan (who asked first, at t=42) acquires the lock first, at t=70 (once bob releases), and erin is forced to wait until ivan releases at t=80 — locking preserves "whoever asked first goes first" instead of letting both proceed and race.
3. **Yes** — an attempt can have `wait_ms == 0` even with earlier attempts against the same key already processed, as long as `key_free_at` has already fallen back to (or before) this attempt's own `start_time_ms` by the time it's considered — i.e. every previous holder released the lock before this attempt even arrived. `id=10` (judy, `dev/app`, starts at 50ms) is exactly this case: the previous holder (dave) released at 35ms, well before judy arrives at 50ms, so judy acquires immediately with zero wait.

## Verified

```
python -m py_compile lock_sim.py
python -c "import json; json.load(open('attempts.json'))"
python lock_sim.py attempts.json
```

All three run clean — no syntax errors, valid JSON, and the output above is the actual, real output of this reference implementation against this exact dataset (not a hand-written mockup).
