# Boundary Solution: Account and IAM Design for an AI Platform

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different account splits; what should match is the
*shape* of the reasoning: scope every role to exactly one function, treat
public reachability and data sensitivity as independent axes that both
raise the bar, and never let "it was faster to reuse an existing role"
be the actual justification for a grant.

## Part 1 — Per-resource decisions

| Resource | Recommended role | Same account, or separate? | Why |
|---|---|---|---|
| `notebook-env-shared` | `data-science-role`: read-only on `training-dataset-bucket` and `model-artifacts-bucket`; no access to `customer-pii-bucket`, `prod-rds-db`, or `prod-eks-cluster` at all | **Separate** — a dedicated data-science/non-prod account | It's publicly reachable *and* used interactively by many people with varying security hygiene (browser extensions, personal laptops, shared links) — the highest-risk combination in this inventory. Isolating it in its own account means even a full compromise of this box can't reach anything production-facing, regardless of what role mistakes get made inside that account later. |
| `training-cluster-node-1` | `training-role`: read on `training-dataset-bucket`, write on `model-artifacts-bucket`, nothing else | **Separate** — same non-prod/data account as the notebook environment, or its own | Training jobs need real access to real data, but never need to touch the production database, the production cluster, or customer PII — scoping the role to exactly the two buckets it reads and writes removes everything else from its reach entirely. |
| `serving-api-i-01` | `serving-role`: read-only on `model-artifacts-bucket` (to load the model it's currently serving), connect to `prod-rds-db` with an application-scoped DB user, nothing else | **Prod account** (this is the production workload) | The serving API is the thing customers actually hit — it belongs in the account with the strictest change control and monitoring, but its *role* should still be minimal: it never needs `s3:*`, `ec2:*`, or any access to the training or customer-PII buckets to do its job. |
| `ci-runner-vm` | `ci-deploy-role`: push/pull on the relevant ECR-equivalent repos, deploy permissions scoped to `prod-eks-cluster` only, no S3 or RDS access at all | **Separate** — a dedicated CI/CD account, per Session 9.2's landing-zone pattern | The CI/CD system is a machine identity with a very specific job — build and deploy — and per this session's IAM material, it should authenticate with its own scoped identity, not inherit a broad role that happens to also grant it data access it structurally has no reason to need. |
| `model-artifacts-bucket` | No role attached directly; only reachable via `serving-role` (read) and `training-role` (write) | Prod (or a shared data account, if the team wants training and serving to read from the same source of truth) | Buckets don't need their own attached role in this model — what matters is which *other* roles are allowed to reach them, and that list should be exactly two: the role that writes new checkpoints, and the role that reads them to serve. |
| `customer-pii-bucket` | No role attached directly; reachable only by whatever narrow, audited role the specific service that legitimately needs customer data holds (not shown in this scenario's compute inventory — it doesn't exist yet, and that's fine) | **Separate, dedicated account with the strictest boundary of anything in this inventory** | This is the resource where a mistake is most expensive and most likely to be a headline. Nothing in this scenario's current compute — notebook, training, serving, CI — has any legitimate reason to touch it, so nothing should be able to. If a future service genuinely needs it, that's a new, narrowly scoped role, reviewed specifically for that purpose, not an addition to an existing broad one. |
| `training-dataset-bucket` | No role attached directly; reachable only by `training-role` (read) and `data-science-role` (read) | Data/non-prod account | Training data is sensitive but not customer PII — it belongs alongside the compute that actually uses it (training jobs, exploratory notebooks), isolated from production and from customer data specifically. |
| `prod-rds-db` | No IAM role in the traditional sense — access governed by database-level users/credentials, reachable at the network level only from `serving-api-i-01`'s subnet | Prod account | The production database should never be reachable by training jobs, CI runners, or notebooks under any circumstance — its blast radius should be exactly one thing: the serving API that's supposed to query it. |
| `prod-eks-cluster` | Deploy access limited to `ci-deploy-role`; runtime workload identity for whatever's actually running in it, scoped per-workload | Prod account | The cluster running production traffic should only ever be *modified* by the CI/CD pipeline's scoped deploy role — nothing else in this inventory has a legitimate reason to touch it directly. |

## Part 2 — General rules

1. **Publicly reachable resources: default to the narrowest possible
   role, in an isolated account, regardless of how "internal-feeling" the
   resource is.** Public reachability and role scope are not the same
   axis, and treating them as correlated is exactly the mistake this
   account made — `notebook-env-shared` and `serving-api-i-01` are both
   publicly reachable, but they should *not* get the same treatment: the
   serving API is a single, well-tested, narrowly-scoped production
   workload; the notebook environment is used interactively by many
   people with much more variable security hygiene, which argues for
   *more* isolation, not the same amount, even though both share the
   "publicly reachable" label.
2. **Anything touching PII-class data gets its own account boundary,
   full stop — no exceptions for convenience.** Data sensitivity and
   network/role convenience are frequently in direct tension, and this is
   the one category where convenience should never win. A role or account
   boundary around `customer-pii-bucket` should be the single hardest
   thing to get added to in the entire organization, on purpose.
3. **Before attaching an existing role to any new resource, ask "what
   does this specific thing need to do, today" and write a role for
   exactly that — never "what role already exists that's close enough."**
   `platform-admin-role`'s entire failure mode was born from that second
   question being asked instead of the first, repeatedly, until the
   answer was "everything." A one-sentence justification requirement for
   every new role attachment — "this role exists because X needs to do Y
   to Z" — makes the lazy shortcut visible at review time instead of
   invisible forever.
4. **CI/CD's role should be able to deploy and nothing else it doesn't
   strictly need — and, symmetrically, a human's IAM identity generally
   shouldn't be able to deploy directly to production at all**, once
   GitOps (Session 8.3/8.4) is the actual deployment mechanism. The
   asymmetry is intentional: the machine identity gets narrow but
   sufficient permissions to do its one job reliably and repeatably; the
   human identity gets broad *visibility* (read access, logs, dashboards)
   but not a direct production write path, because that path should go
   through the reviewed, git-tracked process GitOps exists to enforce.

## Part 3 — What the current setup gets wrong, structurally

1. **`notebook-env-shared` and `ci-runner-vm` have identical blast radii
   in the current account — every other resource — despite being
   completely different kinds of thing.** One is an interactively-used,
   publicly reachable box touched by many people; the other is an
   unattended machine identity doing one repeatable job. They should have
   wildly different blast radii, and the fact that they don't is the
   clearest single signal that `platform-admin-role` was never actually
   designed — it was copy-pasted onto everything because nobody stopped
   to ask what each resource specifically needed.
2. **A bucket with no role attached and no public exposure of its own can
   still be maximally at risk, because exposure isn't a property of the
   bucket in isolation — it's a property of the account's IAM graph as a
   whole.** `training-dataset-bucket` and `model-artifacts-bucket` pass
   every check the Core exercise's checker runs directly against them
   (`publicly_reachable: false`, no attached role of their own), but
   they're both fully reachable the instant *any* resource holding
   `platform-admin-role` is compromised. This is exactly why
   `compute_blast_radius` has to be a graph traversal instead of a
   per-resource checklist — the risk lives in the edges (which roles
   connect which resources), not just the nodes.
3. **The single highest-leverage fix: split `platform-admin-role`'s
   `s3:*`/`resources: ["*"]` grant off of `notebook-env-shared` first**,
   before anything else. It's the resource combining the two worst
   properties in this inventory — publicly reachable *and* interactively
   used by the largest number of people — so it's the most likely entry
   point, and cutting its blast radius down to nothing (or close to it)
   removes the single most probable path to `customer-pii-bucket` without
   requiring the full multi-account redesign to happen first. A full
   redesign is still the right end state, but a team under time pressure
   should fix the worst single entry point before anything else, not wait
   for a perfect account structure to ship all at once.

## Why this is Session 9.2's setup, not its answer

This project deliberately stops short of a full landing-zone design —
that's Session 9.2's job. What this project asks you to internalize
first is the *reasoning* a landing zone automates: which resources need
isolation from which others, and why, based on public reachability, data
sensitivity, and function — not the specific multi-account tooling
(organizations, SCPs, account vending) that implements that reasoning at
scale.
