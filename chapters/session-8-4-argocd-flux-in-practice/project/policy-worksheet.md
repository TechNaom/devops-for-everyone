# Policy Worksheet: Sync Policy and Promotion Review for a Model-Serving Platform

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Sync policy per environment, for this model-serving Application specifically

For each environment, decide the sync policy `answer-model-svc` should
actually run — not what's currently deployed
(`current-model-platform-applications.json`, which copy-pastes the same
policy everywhere), but what you'd design on purpose for a model-serving
service. Fill in `automated_sync`, `self_heal`, `prune`, and whether a
**custom** health check is required, then justify each environment's
column in one or two sentences.

| Setting | dev | staging | prod |
|---|---|---|---|
| `automated_sync` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `self_heal` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| `prune` | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Custom health check required? | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| Why | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

Specifically address: is `automated_sync` + `self_heal: true` on `prod`
automatically the right call for a model-serving Application, the way it
might be for a stateless app-layer service — or is there a real argument
for `prod` to run on manual sync (or automated without selfHeal)
specifically so a human watches the rollout and health status in real
time before a model-checkpoint promotion actually takes effect?

## Part 2 — Reviewing the two promotion PRs

For each of the two given PRs, decide: how many reviewers should be
required, should merging require an eval-score gate, should it require
`canary_tested: true` before merge is even allowed, and should merging the
PR trigger an automatic prod rollout (via selfHeal) or require a
separate, deliberate manual sync step. Justify each answer.

| Question | `promotion-app-code-pr.json` (PR-4821) | `promotion-model-checkpoint-pr.json` (PR-4822) |
|---|---|---|
| Reviewers required | ___FILL_ME___ | ___FILL_ME___ |
| Eval-score gate required? | ___FILL_ME___ | ___FILL_ME___ |
| Must be canary-tested before merge? | ___FILL_ME___ | ___FILL_ME___ |
| Merge triggers automatic prod rollout, or requires manual sync? | ___FILL_ME___ | ___FILL_ME___ |
| Why | ___FILL_ME___ | ___FILL_ME___ |

## Part 3 — The validator's blind spots

`sync_policy_validator.py` flags all three of this platform's Applications
`HIGH_RISK` for the same reason (missing health check), and has no concept
of a pull request, a reviewer count, an eval-score delta, or canary
testing at all. Answer, in a few sentences each:

1. Is it safe to treat "the sync-policy validator reports no HIGH_RISK
   Applications" as equivalent to "this platform is safe to promote model
   checkpoints through"? Why or why not?
2. What category of risk does this scenario expose that no version of
   `sync_policy_validator.py` — no matter how many more sync-policy fields
   you added to it — could ever catch, because it isn't a property of the
   deployed Application at all? Where does that category of risk actually
   need to be enforced instead (a PR template, a required-reviewers rule,
   a separate eval-gate check, a branch protection rule)?
