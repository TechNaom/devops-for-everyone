# Boundary Worksheet: Account and IAM Design for an AI Platform

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `boundary-solution.md` once you've made a genuine attempt.

## Part 1 — A boundary decision for each resource

For each resource from `scenario.md`, decide: what role should actually
be attached to it (name it and describe its scope in one line — don't
write a full IAM policy), and whether it belongs in the *same* account as
`serving-api-i-01`, or a *separate* account. Justify each in one or two
sentences.

| Resource | Recommended role (name + scope) | Same account as serving, or separate? | Why |
|---|---|---|---|
| `notebook-env-shared` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `training-cluster-node-1` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `serving-api-i-01` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `ci-runner-vm` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `model-artifacts-bucket` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `customer-pii-bucket` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `training-dataset-bucket` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `prod-rds-db` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `prod-eks-cluster` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just this scenario's specific resources

A design that only covers these nine resources is useless the moment a
*new* one shows up next quarter. State a general rule for each:

1. **Any resource that's publicly reachable** — rule: ___FILL_ME___.
   Should network reachability alone ever justify a narrower IAM role than
   an otherwise-identical internal resource would get? Justify your
   answer using `notebook-env-shared` and `serving-api-i-01` — both are
   publicly reachable, but should they get the *same* treatment?
2. **Any resource that touches `customer-pii-bucket` or data like it** —
   rule: ___FILL_ME___. Should PII-adjacent data ever share an account,
   or even a role's resource scope, with anything else, regardless of how
   convenient that would be?
3. **Any new compute resource added for a new function** (a re-ranker
   service, a batch-evaluation job, a second training pipeline) — rule:
   ___FILL_ME___. What question should someone ask *before* attaching an
   existing role to it, so `platform-admin-role`'s mistake doesn't happen
   again with a different role name?
4. **The CI/CD runner specifically** — rule: ___FILL_ME___. Given Session
   8.3/8.4's GitOps material, what should a CI/CD system's role be allowed
   to do that a human's IAM identity typically shouldn't, and vice versa?

## Part 3 — What the current setup gets wrong, structurally

1. Run `blast_radius.py` yourself against both `notebook-env-shared` and
   `ci-runner-vm`. Compare the two blast radii. Are they meaningfully
   different in this account? Should they be, given what each resource
   actually is? ___FILL_ME___
2. `training-dataset-bucket` and `model-artifacts-bucket` have *no* role
   attached to them directly, and no `publicly_reachable` flag set to
   true — by the Core exercise's own checker, neither one shows up as a
   "finding" on its own. Explain why they're still at serious risk in this
   account, and what that says about analyzing a bucket's exposure in
   isolation versus analyzing the account's IAM graph as a whole.
   ___FILL_ME___
3. If you had to make exactly **one** change today, before any full
   redesign, that would cut this account's worst blast radius the most —
   not the ideal end state, the highest-leverage single fix — what would
   it be, and why? ___FILL_ME___
