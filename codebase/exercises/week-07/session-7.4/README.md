# Exercise — Session 7.4: State Management at Scale

## State-Locking Simulator

**Goal:** Implement the state-locking algorithm from the chapter — the same mechanism an S3+DynamoDB backend (or Terraform Cloud's native locking) uses to make sure two `terraform apply` operations against the same state key never run concurrently, even when several `apply` attempts, from several users, are fired off against several different environments at overlapping times.

### Requirements — no real Terraform backend needed

There is no S3 bucket, no DynamoDB table, and no Terraform Cloud wired up for this exercise, and none is needed. This is a pure, deterministic discrete-event simulation over a fixed list of `apply` attempts (`attempts.json`) — validated by simply running it with `python`, the same constraint noted throughout this program's exercises. Nothing here talks to a network, a real backend, or real infrastructure.

### Instructions

1. Open `lock_sim.py`.
2. Fill in the one TODO: `simulate_locking(attempts)`. The full algorithm is spelled out step-by-step in the function's docstring — in short:
   - Group attempts by `state_key` — each key has its own, entirely independent lock and timeline. An `apply` against `dev/app` never blocks, and is never blocked by, an `apply` against `prod/network`.
   - Within each `state_key`'s group, process attempts in `start_time_ms` order (ties broken by `id`).
   - Track one `key_free_at` time per `state_key`. Each attempt's `acquired_at_ms` is `max(start_time_ms, key_free_at)`; `wait_ms` is how long it sat blocked; `released_at_ms` is `acquired_at_ms + duration_ms`.
   - Separately, compute which *pairs* of attempts against the same `state_key` would have collided if locking didn't exist at all — pairs whose *original* `[start_time_ms, start_time_ms + duration_ms)` windows overlap.
3. Run it:
   ```
   python lock_sim.py attempts.json
   ```

### The dataset

`attempts.json` contains 10 `apply` attempts across three `state_key`s (`prod/network`, `dev/app`, `staging/app`), from six different users, with deliberately overlapping start times within each key so that both the locking behavior and the would-be-collision detection have real cases to exercise — including one state_key (`prod/network`) with four attempts stacking up and blocking each other in sequence.

### What "done well" looks like

Your simulator should print, per `state_key`, every attempt's acquired/released/wait times and status (`acquired immediately` vs. `blocked, then acquired`), the would-be collisions if locking didn't exist, and a final summary (total attempts, how many were blocked, total wait time, total collisions locking prevented). Before checking the solution, answer in your own words:

1. Which `state_key` has the most contention (highest total wait time), and why — look at how many attempts target it and how much their original windows overlap.
2. For `prod/network`, attempt `9` (ivan, starts at `42ms`) and attempt `5` (erin, starts at `50ms`) — do their *original* windows overlap? Would they have collided without locking? Walk through the acquired/released times to see whether locking changes which one runs first.
3. Is it possible for an attempt to have `wait_ms == 0` even though an earlier attempt against the same `state_key` is still in the queue? Under what condition?

### Debug the Reasoning

A teammate says: "since attempt 9 (ivan) starts at `42ms` and attempt 5 (erin) starts at `50ms`, and ivan started first, ivan should acquire the lock first — the simulator has a bug if erin's `apply` ends up running before ivan's finishes." Is the teammate right? Walk through what `key_free_at` actually is for `prod/network` at `t=42ms` before answering.

<details>
<summary>Click to reveal a model answer</summary>

The teammate is wrong about there being a bug, but the underlying instinct — "does start order guarantee acquisition order?" — is worth checking carefully. Attempts are processed in `start_time_ms` order, so ivan's attempt (starts at 42ms) is considered *before* erin's (starts at 50ms) regardless of what's happening on the lock at either instant. What actually happens: by `t=42ms`, `prod/network`'s lock is still held by bob's earlier attempt (acquired at 40ms, held for 30ms, released at 70ms) — so ivan's attempt is blocked and can only acquire the lock at `acquired_at_ms = max(42, 70) = 70ms`, released at `80ms`. Erin's attempt, starting at `50ms`, is processed *after* ivan's in the simulation (since 50 > 42), and because ivan is holding `key_free_at` at 70ms when erin's attempt is processed, erin's `acquired_at_ms = max(50, 80) = 80ms` — after ivan releases. So the *processing order* (by start time) is preserved, and so is the *acquisition order* (ivan acquires before erin, at 70ms vs. 80ms) — nothing runs out of order here, and there's no bug. What changes is only *when* each one actually gets the lock, not the relative order between them, because ties are always broken by whoever asked first (by `start_time_ms`).

</details>

## Solution

See `codebase/solutions/week-07/session-7.4/` for a complete, runnable reference implementation, including the real output from running it against this exact `attempts.json`.
