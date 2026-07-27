# Project Scenario: Splitting Shared AI-Infrastructure State

**Session 7.4 — State Management at Scale, Pro-path project**

## The situation

You're a platform engineer at an AI company that's grown fast. Two years ago, when the org had one small ML team, someone stood up a single Terraform project — one `backend` block, one state file, one S3 key — covering essentially all of the company's cloud footprint: the shared VPC and subnets, a NAT gateway, an EKS cluster, GPU node pools for model training, the networking and load balancers in front of production model-serving endpoints, an internal feature store's database, and the CI/CD runners' infrastructure. It was one repo, one `terraform apply`, and for a one-team company, it worked.

The org today looks nothing like that anymore:

- **The Research team** trains large models on the shared GPU node pools — spinning up and tearing down training clusters frequently, often several times a week, sometimes needing new subnets or node groups for a specific run.
- **The Inference/Serving team** runs the production model-serving endpoints that live customer traffic depends on — networking changes here are rare, but any mistake is a customer-facing incident, not an internal inconvenience.
- **The MLOps/Data team** owns the feature store database and the pipelines that populate it — infrastructure that both Research and Inference depend on reading from, but that neither team should be able to accidentally reconfigure.
- **The Platform team** (you) owns the foundational shared resources — the VPC itself, the EKS cluster's control plane, the CI/CD runner infrastructure — that every other team's resources are built inside of or depend on.

Twice in the last quarter, a Research-team `apply` meant to add a training-cluster subnet has caused Terraform to recompute and briefly disrupt something in the Inference team's serving networking, purely because both live in the same state file and the same `apply` reconciles everything in it. Both incidents were caught and rolled back quickly, but the second one caused several minutes of elevated latency on a customer-facing endpoint, and it's the second time — not the first — that this has happened.

## What you're asked to design

You are **not** asked to write the actual Terraform code for every resource. You're asked to produce a written state-splitting strategy and a starting `backend` configuration a teammate could implement from — the architectural decision, not the full migration.

Specifically, you need to design and justify:

1. **State file boundaries** — a concrete list of which resources belong in which state file (you do not need to enumerate every single resource; group by logical boundary — "VPC + core networking," "EKS control plane," "Research team GPU node pools," "Inference team serving networking," "MLOps feature-store infrastructure," "CI/CD runners," etc. — and be explicit about which state file each group lands in).
2. **Team ownership boundaries** — which team owns (can `apply` against) which state file(s), and why the boundary is drawn where it is, tied back to which team's *day-to-day change frequency and blast-radius tolerance* justifies its own isolated state.
3. **A locking and access-control policy per resulting state file** — who can run `apply` versus who can merely *read* state (Part 4 of the chapter: read access to state is a distinct, equally serious access-control question), and what backend/locking configuration each state file needs.
4. **A coordination process for genuinely cross-boundary changes** — a shared VPC change that legitimately needs to touch both the Platform team's foundational state and, indirectly, every other team's resources built on top of it. How is that coordinated without collapsing back into one giant state file "just for this one case"?
5. **A migration note** — realistically, you can't just delete the old giant state file and start over; briefly describe, at a high level, how `terraform state mv` (or an equivalent state-splitting mechanism) is used to move existing resources into their new, split state files without destroying and recreating real infrastructure.

## Files to work from

- `state-strategy-template.md` — a structured template for your written plan; fill in every section.
- `backend-config-template.tf` — a set of `terraform { backend "s3" { ... } }` blocks with `TODO`s marking where your state-file boundaries, bucket keys, and access-control decisions belong.

Compare your finished plan and configuration against `solution/solution.md` once you've made a genuine attempt — it includes full reasoning, not just filled-in values.
