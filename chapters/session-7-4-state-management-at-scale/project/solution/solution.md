# Solution: Splitting Shared AI-Infrastructure State

Reference reasoning for [`../scenario.md`](../scenario.md), filling in
[`../state-strategy-template.md`](../state-strategy-template.md) and
[`../backend-config-template.tf`](../backend-config-template.tf). This is
one reasonable, well-justified plan — not the only correct answer. Compare
your own numbers and reasoning against the *shape* of this one: concrete
state-file boundaries, ownership tied to real change-frequency/blast-radius
tolerance, a read-vs-apply access-control table, a concrete cross-boundary
coordination process, a migration note, and a justification that ties back
to the actual recurring incident in the scenario.

---

## 1. State file boundaries

| State file (S3 key) | Contains | Why this boundary |
|---|---|---|
| `platform/core-network.tfstate` | VPC, subnets, NAT gateway, route tables, shared security groups | The one thing every other team's resources are built inside of — changes here are rare and high-blast-radius by nature, so it gets the most conservative access policy of all six files |
| `platform/eks-control-plane.tfstate` | EKS cluster control plane, cluster-level IAM roles, core add-ons (CNI, DNS) | Structurally similar to core networking: foundational, rarely changed, everything else runs *inside* it |
| `research/gpu-pools.tfstate` | Research team's GPU node pools, node-pool-specific autoscaling config, training-cluster-specific subnets carved out of the core VPC's CIDR ranges | Research changes this several times a week — the highest change frequency of any team here — and every one of those changes was, until this project, capable of touching Inference's networking purely by shared state |
| `inference/serving-network.tfstate` | Load balancers, ingress rules, and networking specific to production model-serving endpoints | Directly in front of live customer traffic; changes are rare but a mistake here is a customer-facing incident, the opposite risk profile from Research's frequent-but-contained changes |
| `mlops/feature-store.tfstate` | Feature-store database, its subnet group, its security group, the pipeline infrastructure that populates it | Depended on (read-only, at the application layer, not the Terraform-state layer) by both Research and Inference, but neither should be able to reconfigure it |
| `platform/cicd-runners.tfstate` | CI/CD runner compute, runner-specific IAM roles | Cross-cutting infrastructure every team's pipelines depend on, but no single product team owns changes to it |

## 2. Team ownership boundaries

- **Platform team** owns `core-network`, `eks-control-plane`, and
  `cicd-runners` because these are foundational, low-change-frequency,
  and every other team's resources depend on them existing correctly —
  the appropriate owner is the team responsible for the whole
  organization's infrastructure floor, not any single product team.
- **Research team** owns `research/gpu-pools` because they are the ones
  making frequent, iterative changes here (new training clusters, new
  node groups, several times a week) — isolating this state means their
  high change frequency no longer has any path to touch anyone else's
  resources, which is the entire fix for the scenario's recurring
  incident.
- **Inference team** owns `inference/serving-network` because they are
  the ones who understand the actual production traffic patterns and
  risk tolerance for this specific networking, and because isolating it
  means Inference's blast radius is now bounded to only what Inference
  itself changes — no longer exposed to Research's apply cadence at all.
- **MLOps/Data team** owns `mlops/feature-store` because they're
  responsible for the pipelines that populate it and the schema/infra
  changes that affect it; Research and Inference consume data *from* the
  feature store at the application layer, which does not require either
  of them to have any Terraform-level access to its infrastructure.

## 3. Locking & access-control policy per state file

| State file | Who can `apply` | Who can read state | Locking mechanism |
|---|---|---|---|
| `platform/core-network.tfstate` | Platform team only, via a scoped IAM role, with a required PR review from a second Platform engineer before any `apply` | Platform team; read-only IAM role available to Research/Inference/MLOps leads for visibility (e.g. to look up a subnet CIDR), but no write path | S3 backend + native S3 conditional-write locking (or DynamoDB table `org-terraform-locks`) |
| `platform/eks-control-plane.tfstate` | Platform team only, same PR-review requirement as core-network | Platform team; SRE/on-call read access for incident response | Same S3/DynamoDB locking |
| `research/gpu-pools.tfstate` | Research team engineers, via a Research-scoped IAM role — no cross-team review required, since the blast radius is now contained to Research's own resources | Research team; Platform team read access for capacity-planning/cost visibility across all GPU pools org-wide | Same S3/DynamoDB locking, separate bucket key/lock entry so Research's frequent applies never contend with any other team's lock |
| `inference/serving-network.tfstate` | Inference team engineers only, via an Inference-scoped IAM role, **with a required second-engineer approval on every apply** (stricter than Research's, because this state sits directly in front of live customer traffic) | Inference team; Platform team read access for incident response | Same locking mechanism, its own key/lock entry |
| `mlops/feature-store.tfstate` | MLOps/Data team only | MLOps/Data team; no blanket read access for Research or Inference (they consume feature-store *data* through the application layer, e.g. an API or a table grant — not by reading this state file, which may contain the database's master credentials in plaintext per Part 4 of the chapter) | Same locking mechanism, its own key/lock entry |
| `platform/cicd-runners.tfstate` | Platform team only | Platform team; broader read access is unnecessary since no other team needs runner infrastructure details to do their own work | Same locking mechanism, its own key/lock entry |

The one policy that applies uniformly: **every state file gets its own S3
key and its own lock entry** — never a shared lock across files — so that
even within one team's own applies, an operation against one state file
never blocks (or is blocked by) an operation against a different one.

## 4. Cross-boundary coordination process

A genuinely cross-boundary change — say, Research needs a new subnet
carved out of the core VPC's CIDR range for a new training cluster:

1. **Research opens a request against the Platform team**, specifying the
   exact CIDR range and AZ needed, in the same tracking system used for
   any other cross-team infrastructure request (not an ad-hoc Slack
   message) — this is a deliberate paper trail, not a norm to be
   remembered informally.
2. **Platform team applies the change to `core-network.tfstate` only** —
   adding the new subnet and any necessary route-table entries — through
   their normal PR-reviewed process. This `apply` never touches
   `research/gpu-pools.tfstate` or `inference/serving-network.tfstate` at
   all; it only ever modifies the one state file Platform owns.
3. **Once the new subnet exists** (a real, already-applied resource with
   a real subnet ID), **Research references it by ID or by a Terraform
   remote-state data source** (`terraform_remote_state` pointed at
   `core-network.tfstate`, read-only) in their own
   `research/gpu-pools.tfstate` apply, to build the new node group inside
   that subnet. Research's own apply only ever touches their own state
   file — it reads Platform's state as an input, but never writes to it.
4. **What prevents this from becoming an excuse to merge state back
   together:** the read-only `terraform_remote_state` data source is the
   entire mechanism that makes this workable without a shared state file
   — Research can consume an *output* of Platform's state (a subnet ID)
   without ever having write access to it, or any ability for their
   `apply` to touch anything Platform owns. If a request instead required
   Research to directly modify something inside `core-network.tfstate`,
   that's a signal the request itself is mis-scoped (it's actually a
   Platform-team change, requested by Research, not a Research-team
   change) — not a justification for re-merging the states.

## 5. Migration note

The existing giant state file isn't deleted and rebuilt from scratch —
that would destroy and recreate real, already-running infrastructure
(new resource IDs, new load balancers, likely real downtime). Instead:
each new, split state file is initialized empty with its own backend
config, and `terraform state mv -state-out=<new-state-file> <resource
address>` is run once per resource (or per `module` block, if the
existing config is already reasonably modularized) to move that
resource's existing state entry into its new home — Terraform updates its
bookkeeping without touching the real cloud resource at all. The
`.tf` files themselves are split into the matching set of directories
(mirroring Part 3/Part 4 of the chapter: separate directories, each with
their own backend block) at the same time, so that after the migration,
each directory's `terraform plan` comes back clean (no unexpected diff)
against its slice of already-existing infrastructure — confirming the
move preserved every resource without any create/destroy.

## 6. Why this fixes the recurring incident, not just relocates it

The scenario's recurring incident happened because a Research-team
`apply` — intended only to add a training-cluster subnet — forced
Terraform to reconcile *every* resource in the shared state file,
including Inference's serving networking, purely because they lived in
the same file and the same `apply` operation. Splitting state along these
boundaries removes that mechanism entirely, not just makes it less
likely: Research's `apply` against `research/gpu-pools.tfstate` has
**no path** to touch anything declared in `inference/serving-network.tfstate`
— it's not declared there, it's not read by that apply, and Terraform has
no reason to ever compute a diff against it. The only place these two
teams' infrastructure connects is through the read-only
`terraform_remote_state` reference to Platform's core-network outputs
(a subnet ID), which is a one-way, read-only dependency, not a
shared-write blast radius. This is the same principle as least-privilege
access control, applied to infrastructure state rather than to a person's
permissions: each team's `apply` can only ever affect what's declared in
*their own* state, which is precisely the boundary the original
single-state-file setup erased.

## Verified

`backend-config-template.tf` with all `TODO`s filled in (bucket names,
keys, region, DynamoDB table) parses as syntactically valid HCL when
checked with `terraform fmt -check` / `terraform validate` against each
individual backend block placed in its own root module directory — each
block is a self-contained, standard `terraform { backend "s3" { ... } }`
configuration using only documented S3-backend arguments (`bucket`,
`key`, `region`, `dynamodb_table`, `encrypt`), with no invented syntax.
