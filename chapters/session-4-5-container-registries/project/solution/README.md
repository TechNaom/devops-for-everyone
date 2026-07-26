# Solution: Multi-Policy Retention Report

Reference implementation for the Session 4.5 project.

## Run it

```
python multi_policy_checker.py registry_data_multi.json policies.json
```

## What changed vs. the Core exercise's single-policy checker

- **Policies are now data, not constants.** `policies.json` maps an image
  *class* (`"release"`, `"dev"`) to its own policy object, instead of one
  hardcoded `RECENT_DAYS`/`KEEP_LAST_N`/`DANGLING_DAYS` for the whole
  registry. `evaluate_class()` reads whichever policy applies to the class
  it's currently processing.
- **A `keep_forever` escape hatch.** The `release` class's policy is just
  `{"keep_forever": true}` — `apply_keep_forever()` short-circuits the whole
  recent/old/per-branch pipeline and keeps everything in that class,
  regardless of age. This is what actually captures "release images never
  expire" without the caller having to pass an absurdly large `recent_days`.
- **Storage-aware reporting.** Every image now carries a `size_mb`.
  `compute_reclaimed_mb()` sums the size of every image marked for deletion
  across *all* classes, and `format_size()` renders that as MB or GB
  depending on magnitude — the number that actually matters to whoever
  approves running the cleanup for real.
- **A genuinely human-readable report**, grouped by class, each with its own
  subtotal, followed by a grand total — structured the way you'd actually
  want it to read in a change-approval ticket, not just a flat dump of
  keep/delete lines.

## Expected output against the sample data

Two classes in `registry_data_multi.json`:

- **`release`** — two semantic-version tags, both far outside any normal
  retention window (roughly 200 and 260 days old) — both **KEPT**, because
  the `release` policy is `keep_forever`. Reclaimed: 0 MB.
- **`dev`** — six tagged images on a `sandbox` branch plus two untagged
  images, under a policy of `recent_days=14`, `keep_last_n=2`,
  `dangling_days=3`:
  - The two most recent tagged images (~4d, ~9d old) — **KEPT** (within the
    14-day recent window).
  - Of the four older tagged images (~19d–~39d old), the two most recent
    — **KEPT**; the two oldest — **DELETED** (past `keep_last_n=2`).
  - The untagged image ~0 days old — **KEPT** (within the 3-day dangling
    window); the untagged image ~9 days old — **DELETED**.
  - Subtotal reclaimed: 122 MB.

**Grand total:** 10 images, 7 kept, 3 deleted, **122 MB reclaimed**.

## Verified

```
python -m py_compile multi_policy_checker.py   # no output = syntactically valid
python multi_policy_checker.py registry_data_multi.json policies.json   # prints full report
```

## The trade-off worth writing down

Notice that `release` and `dev` aren't just "the same policy with different
numbers" — `release` opts out of the age-based logic entirely. That's a
deliberate design choice: a policy engine that only supports "a number of
days" can't express "never" cleanly (you'd have to fake it with something
like `recent_days: 999999`, which is fragile and easy to get subtly wrong).
Supporting an explicit `keep_forever` flag, checked first and short-circuited,
is a small amount of extra code that makes an important business rule
("we never auto-delete a shipped release") impossible to violate by
accident — which is exactly the kind of small design decision an architect
is expected to make and be able to justify, not just "the code got a bit
longer."
