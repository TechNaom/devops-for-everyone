# Policy Solution: Sync Policy and Promotion Review for a Model-Serving Platform

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specifics; what should match is the *shape* of
the reasoning: sync policy for a model-serving `prod` Application deserves
different treatment than an app-layer service's, and a model-checkpoint
promotion PR needs a genuinely different review bar than an app-code PR —
not because model changes are inherently more dangerous in the abstract,
but because ordinary code review and ordinary sync-policy defaults were
never built to catch what's specific to a model artifact.

## Part 1 — Sync policy per environment

| Setting | dev | staging | prod |
|---|---|---|---|
| `automated_sync` | true | true | true |
| `self_heal` | true | true | true |
| `prune` | true | true | true |
| Custom health check required? | Recommended, not mandatory | **Yes, mandatory** | **Yes, mandatory** |
| Why | Fast iteration matters most here; a missed health-check gap costs little since nothing dev-only is user-facing. | This is the platform's first real signal against something close to real traffic patterns — a custom health check here catches a broken checkpoint before it ever reaches prod. | Same reasoning as staging, at higher stakes — "the pod is Running" telling you nothing about whether the model actually loaded is least acceptable exactly where the blast radius is largest. |

**On `automated_sync` + `self_heal` for `prod` specifically:** keep both
enabled, but don't treat that as equivalent to "prod auto-releases the
moment a promotion PR merges" — the two are commonly conflated, and
they're not the same guarantee. `automated_sync` + `self_heal` genuinely
useful in prod for the reason Session 8.4 argues throughout: without it,
undetected drift (a stray manual change, a resource someone hand-patched)
can sit unreconciled indefinitely, which is a worse failure mode for a
production model-serving system than "reconciliation is a little faster
than a human would like." The place a real, deliberate gate belongs is
**upstream of the merge**, not in the sync policy — a promotion PR that
required an eval-score gate, a required canary run, and a specific
reviewer *before* it's allowed to merge is a more precise, more reviewable
control point than making prod resist automated reconciliation. A team
that instead disables `automated_sync` on prod specifically to force a
human to "watch the rollout" is a defensible alternative choice, but it's
solving the wrong problem if the actual risk is an unreviewed *promotion
decision* — automated sync isn't what made that decision unreviewed, a PR
process with no eval gate is.

## Part 2 — Reviewing the two promotion PRs

| Question | PR-4821 (app-code) | PR-4822 (model-checkpoint) |
|---|---|---|
| Reviewers required | 1 | **2**, including at least one reviewer with context on the eval benchmark, not just an on-call engineer |
| Eval-score gate required? | No — `eval_score_delta` doesn't apply to an app-layer change | **Yes** — a negative delta (`-0.4`) should block merge by default, same direction-sensitive reasoning Session 8.1's model-promotion project used |
| Must be canary-tested before merge? | No | **Yes** — `canary_tested: false` here means this checkpoint has never run against real traffic; merging straight to prod skips the platform's best chance to catch a regression the benchmark didn't cover |
| Merge triggers automatic rollout, or requires manual sync? | Automatic (existing `automated_sync` handles it — nothing about this change needs a human to physically watch it roll out) | **Manual** — even after the PR itself is approved, a human should trigger the sync deliberately and watch health status in real time, specifically because this is exactly the kind of promotion where "applied without error" (Synced) and "actually working" (Healthy) can diverge in a way that matters |
| Why | Ordinary code change, ordinary review, ordinary rollout — nothing here needs a different bar than any other well-tested service change. | A negative eval delta and no canary testing are two independent red flags this PR is not ready for prod, and the review process is the only place that can catch either one — `sync_policy_validator.py` structurally cannot see a PR at all. |

## Part 3 — The validator's blind spots

1. **No, it is not safe to treat a clean sync-policy report as equivalent
   to "this platform is safe to promote checkpoints through."** The
   validator's HIGH_RISK flag on all three current Applications is about
   the *deployed* Application's configuration — missing health checks.
   Fixing that flag (adding a custom health check everywhere) makes the
   *already-running* workload's health signal trustworthy. It says nothing
   at all about whether the *next* promotion PR — like PR-4822, with a
   real quality regression and no canary testing — should have been
   allowed to merge in the first place. A perfectly configured Application
   can still get a genuinely unsafe checkpoint promoted into it, because
   the sync policy and the promotion review are two separate control
   points solving two separate problems.
2. **The blind spot is the entire promotion *review process* — nothing
   about a pull request, a reviewer, an eval score, or canary testing is a
   property of a deployed Application at all**, no matter how many more
   sync-policy fields a validator like this one grew. `sync_policy_validator.py`
   inspects `automated_sync`, `self_heal`, `prune`, and
   `health_check_configured` because those are the fields that live on the
   Application resource itself, in the cluster, after a sync has already
   happened. A promotion PR's reviewer count, its eval-score delta, and
   whether the candidate has been canary-tested all have to be enforced
   *before* that point — in a PR template requiring those fields to be
   filled in, in a required-reviewers branch-protection rule scoped to the
   `environments/prod/` path specifically, and in a separate automated
   check (an eval-gate CI job, the same kind Session 8.1 introduced) that
   runs against the PR itself, not against anything ArgoCD can see once
   the change is already merged and synced.
