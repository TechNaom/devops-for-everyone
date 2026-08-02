# Policy Worksheet: RBAC and Repo-Structure Policy for a Multi-Team GitOps Setup

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Decide each of this scenario's 6 pull requests

For each PR from `scenario.md`, decide what your policy should require
before it can merge — choosing from **AUTO-MERGEABLE** (any one approving
review from the owning team is enough), **REQUIRES SECOND APPROVER**
(owning team plus one additional named role), **BLOCKED — WRONG PATH**
(the author has no standing to touch this path at all, regardless of
content), or **BLOCKED — MUST SPLIT** (the PR bundles paths that must be
reviewed and merged separately), and justify it in one or two sentences.

| PR | Your decision | Why |
|---|---|---|
| 1. `web`, dev, own path | ___FILL_ME___ | ___FILL_ME___ |
| 2. `web`, prod, `ml-platform`'s path | ___FILL_ME___ | ___FILL_ME___ |
| 3. `ml-platform`, prod, own path, model-version promotion | ___FILL_ME___ | ___FILL_ME___ |
| 4. `ml-platform`, staging, own path, replica scale | ___FILL_ME___ | ___FILL_ME___ |
| 5. `data`, prod, own path + `ml-platform`'s path bundled | ___FILL_ME___ | ___FILL_ME___ |
| 6. `ml-platform`, `argocd/application.yaml` | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just this scenario's specific PRs

A policy that only covers these 6 PRs is useless the moment a *different*
one shows up next month. State a general rule for each category:

1. **Path ownership** — rule: ___FILL_ME___. Should CODEOWNERS-style
   enforcement (a team can only get an approving review counted from
   someone with standing on that specific path) be automatic and
   mechanical, or a matter of review discipline people are trusted to
   follow? Justify your choice using PR 2 as the test case.
2. **`dev` vs. `staging` vs. `prod`, for the SAME team modifying its OWN
   path** — rule: ___FILL_ME___. Should the approval bar rise simply
   because the environment is more sensitive, independent of what kind of
   change it is? Justify using PR 1 vs. PR 4 vs. PR 3.
3. **Any PR touching a model-artifact deployment's image version, in
   `prod`, from the owning team** — rule: ___FILL_ME___. Given that
   merging *is* the deploy — there's no separate approval step after
   this — what specifically does the PR need to carry before merge
   (an eval-gate result reference from Session 8.1? a specific named
   approver role, distinct from "any second `ml-platform` engineer"?)
   for a promotion like PR 3 to be safe to auto-reconcile the instant it
   merges?
4. **PRs that touch more than one team's ownership path in a single
   change** — rule: ___FILL_ME___. Should this ever be allowed, and if
   so, under what condition (a genuinely coupled change that can't be
   split, e.g. a shared config file) versus never (PR 5's case)?
5. **PRs touching repo-level configuration that changes what the agent
   itself trusts** (`argocd/application.yaml`, `CODEOWNERS`, branch
   protection settings) — rule: ___FILL_ME___. Should any single team,
   including the team that most frequently needs prod access, ever be
   able to merge this kind of change without a distinct, higher-tier
   review? Justify using PR 6 and Session 8.3's push-vs-pull argument
   about what the agent actually trusts.

## Part 3 — Does repo structure alone solve this, or does RBAC have to layer on top?

1. Could this scenario's problems be solved by directory structure and
   CODEOWNERS alone, with no additional RBAC layer (e.g., cluster-level
   Kubernetes RBAC, or a separate approval workflow tool)? What's the
   specific thing directory structure and CODEOWNERS *can't* express on
   their own — think specifically about PR 3's need for an eval-gate
   reference versus PR 1's need for basically nothing beyond a normal
   review.
2. If a `data`-team engineer's GitHub account is compromised, walk through
   exactly what your policy limits them to, worst case, across all six
   PR types above. Is there any PR type in this scenario where a
   compromised `data`-team account could still cause `ml-platform`-level
   or repo-trust-level damage under your policy? If so, is that
   acceptable, or does it point to a gap Part 2 needs to close?
