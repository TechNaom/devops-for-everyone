# Scenario: Sync Policy and Promotion Review for a Model-Serving Platform

A platform team runs `answer-model-svc`, a model-serving API, through
three ArgoCD Applications — `answer-model-dev`, `answer-model-staging`,
`answer-model-prod` — one per environment, each pointing at its own
`environments/<env>/` path in the same deploy repo (Session 8.4, Part 4).
When the team first set this up, they copy-pasted the same sync policy
across all three Applications because it was the fastest way to get
something working: automated sync, `selfHeal: true`, `prune: true`,
everywhere, with no custom health check configured anywhere.

## What the Core exercise's validator catches — and what it can't

Run `sync_policy_validator.py` (the Core exercise's reference solution,
copied into this project folder) against
`current-model-platform-applications.json`:

```
python sync_policy_validator.py current-model-platform-applications.json
```

All three Applications come back `HIGH_RISK`, all for the same reason:
automated sync with no health check configured. That flag is correct and
worth fixing — Session 8.4's Part 4 is explicit that a model-serving
Application needs a custom health check, not the Kubernetes default, and
none of these three has one. But fixing that one flag doesn't answer two
harder questions the validator was never built to ask at all:

1. **Should `dev`, `staging`, and `prod` actually run the *same* sync
   policy for a model-serving service?** The validator only flags a
   missing selfHeal in `prod`, specifically — it has no opinion on whether
   automated sync + selfHeal is even the right default for a model-serving
   `prod` Application in the first place, as opposed to a stateless
   app-layer service.
2. **How should a promotion pull request be reviewed before it's merged
   into `environments/prod/`?** The validator inspects a deployed
   Application's sync-policy fields — it has no concept of a pull request,
   a reviewer count, an eval-score delta, or whether a candidate has been
   canary-tested. Two very different promotion PRs are given below,
   specifically to make this gap concrete.

## The two promotion PRs

- **`promotion-app-code-pr.json`** — `PR-4821`, a one-line timeout-value
  fix in the request-routing layer in front of the model server. Ordinary
  application code; ordinary review practices genuinely cover it.
- **`promotion-model-checkpoint-pr.json`** — `PR-4822`, promoting a new
  fine-tuned checkpoint to `prod`. `eval_score_delta: -0.4` (a real,
  measured quality regression against the benchmark), `canary_tested:
  false` (this checkpoint has never seen real production traffic). Both
  PRs currently require the same single reviewer, because nothing in the
  team's process distinguishes an app-layer change from a model-artifact
  change — the same gap Session 8.1's promotion-gate project explored for
  CI/CD policy, now showing up again at the GitOps layer.

## Core path vs. Pro path in this session

The Core-path takeaway: an Application's sync policy is a real,
inspectable set of fields, and a small set of rules is enough to flag
common misconfigurations — missing selfHeal in prod, missing health
checks, prune without automated sync. The Pro-path judgment: fixing every
flag the validator raises does not, by itself, make this platform safe to
run for a model-serving service specifically — deciding what sync policy
actually belongs in each environment, and how a model-checkpoint
promotion PR needs a different review bar than an app-code PR, is work no
three-field checker was ever going to do, and is the actual work this
project asks you to reason through.
