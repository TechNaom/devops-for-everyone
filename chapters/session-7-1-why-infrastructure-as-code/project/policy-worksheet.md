# Policy Worksheet: Drift-Detection & Alerting for a Shared GPU Cluster

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Classify each of this scenario's 7 findings

For each finding from `gpu_cluster_declared.json` vs.
`gpu_cluster_observed.json`, assign one of three response tiers —
**PAGE** (wake someone up now), **REVIEW** (goes in the next scheduled
review, no immediate action), or **INFORM** (log it, no action needed
unless a pattern emerges) — and justify it in one or two sentences.

| Finding | Your tier | Why |
|---|---|---|
| `bucket-shared-scratch` added, untagged, `public_read: true` | ___FILL_ME___ | ___FILL_ME___ |
| `sg-nlp-serving` gains port 22 open | ___FILL_ME___ | ___FILL_ME___ |
| `bucket-nlp-checkpoints` loses `cost-center` tag (no security change) | ___FILL_ME___ | ___FILL_ME___ |
| `gpu-pool-nlp-h100` flips `spot` from false to true | ___FILL_ME___ | ___FILL_ME___ |
| `gpu-quota-us-east-h100` `requested_count` doubles (8 -> 16) | ___FILL_ME___ | ___FILL_ME___ |
| `alarm-shared-gpu-utilization` `threshold` drops 90 -> 75 | ___FILL_ME___ | ___FILL_ME___ |
| `bucket-vision-checkpoints` `description` wording changes only | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just this scenario's specific findings

A policy that only covers the 7 findings above is useless the moment a
*different* finding shows up next month. State a general rule for each
category:

1. **Any finding involving a `public_read` flip to `true`, or a security
   group gaining a broad CIDR or an unexpected port** — tier:
   ___FILL_ME___. Justify why this category should almost never be
   downgraded to REVIEW or INFORM, regardless of which specific resource
   it's on.
2. **Any finding involving a missing required tag, with no other field
   changed** — tier: ___FILL_ME___. Justify why this category is
   different in kind from category 1, even though both are technically
   "security/compliance" concerns.
3. **Any finding involving a GPU quota or capacity-type field
   (`requested_count`, `count`, `spot`) changing** — tier:
   ___FILL_ME___. This is the hardest category — explain what additional
   information (not visible in the drift report itself) you'd want
   before deciding PAGE vs. REVIEW for a specific instance of this
   category, and what you'd do in the absence of that information.
4. **Any finding that's a pure metadata/cosmetic change** (a description
   string, a display name) **with no effect on behavior, security, or
   cost** — tier: ___FILL_ME___. Justify why even a policy this
   permissive should still log these rather than ignore them silently.

## Part 3 — The classifier's blind spots

`classify_severity` in the Core exercise's `drift_detector.py` has no
rule at all for GPU quota or `spot`/capacity changes — both showed up as
`COSMETIC` in this scenario's report. Answer, in a few sentences each:

1. Is it safe to leave those two categories un-classified (defaulting to
   `COSMETIC`) in a real monthly drift job for this cluster? Why or why
   not?
2. If you extended `classify_severity` with a rule for these two
   categories, what would the rule actually check for — a fixed
   threshold (e.g., "any quota change > X%"), a direction-sensitive rule
   (increases are different from decreases), or something else? Justify
   your choice.
