# State-Splitting Strategy — Template

Fill in every section. Reference `scenario.md` throughout. Numbers, team
names, and backend details should all be concrete — "the Research team's
resources go in their own state file" is a direction, not yet a plan.

---

## 1. State file boundaries

List each resulting state file, what it contains, and a one-line reason
the boundary is drawn there.

| State file (S3 key) | Contains | Why this boundary |
|---|---|---|
| `TODO/core-network.tfstate` | TODO | TODO |
| `TODO/eks-control-plane.tfstate` | TODO | TODO |
| `TODO/research-gpu-pools.tfstate` | TODO | TODO |
| `TODO/inference-serving.tfstate` | TODO | TODO |
| `TODO/mlops-feature-store.tfstate` | TODO | TODO |
| `TODO/cicd-runners.tfstate` | TODO | TODO |

## 2. Team ownership boundaries

For each state file above, name the owning team and justify the boundary
in terms of that team's actual change frequency and blast-radius
tolerance — not just "it feels like theirs."

- **TODO team** owns **TODO state file(s)** because: TODO
- **TODO team** owns **TODO state file(s)** because: TODO
- **TODO team** owns **TODO state file(s)** because: TODO
- **TODO team** owns **TODO state file(s)** because: TODO

## 3. Locking & access-control policy per state file

For each state file: who can `apply`, who can merely *read* state (and
why that's a separate question from who can `apply`, per the chapter),
and what backend/locking configuration it needs.

| State file | Who can `apply` | Who can read state | Locking mechanism |
|---|---|---|---|
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |
| TODO | TODO | TODO | TODO |

## 4. Cross-boundary coordination process

Describe, concretely, what happens when a change genuinely needs to touch
the shared VPC (owned by the Platform team) in a way that affects
resources declared in another team's state file (e.g., a new subnet the
Research team needs for a training cluster). Answer:

- Who initiates the change, and who reviews/approves it?
- What is actually modified in each state file, and in what order?
- What prevents this recurring need from becoming an excuse to merge
  state files back together "just for changes like this"?

TODO — write this out as a numbered process, not a paragraph of vague
principles.

## 5. Migration note

At a high level, describe how you'd move today's single giant state file
into the split state files above without destroying and recreating real,
already-running infrastructure. Name the actual mechanism you'd use.

TODO

## 6. One-paragraph justification

Why does this split state strategy actually fix the recurring incident
described in the scenario (a Research-team `apply` disrupting Inference
team networking), and not just relocate the same problem somewhere else?

TODO
