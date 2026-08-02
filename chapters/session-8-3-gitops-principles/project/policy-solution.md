# Policy Solution: RBAC and Repo-Structure Policy for a Multi-Team GitOps Setup

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific role names or tooling; what should
match is the *shape* of the reasoning: path ownership is mechanical, not a
matter of trust; the approval bar should track the kind of change (a
model-version promotion, specifically) more than it tracks the environment
alone; and anything that changes what the agent itself trusts needs
scrutiny above and beyond even a normal prod change.

## Part 1 — Per-PR decisions

| PR | Decision | Why |
|---|---|---|
| 1. `web`, dev, own path | **AUTO-MERGEABLE** | The author has standing on this exact path, the environment is the lowest-stakes tier, and the change is routine. Requiring anything beyond one approving review from the owning team here is friction with no corresponding safety benefit — this is exactly the low-cost place `dev` is supposed to be. |
| 2. `web`, prod, `ml-platform`'s path | **BLOCKED — WRONG PATH** | The content of the change is irrelevant here — a `web` engineer has no standing on `environments/prod/ml-platform/*` at all, mechanically, regardless of intent or urgency. This is a CODEOWNERS enforcement failure if it's even possible to merge, not a judgment call about whether the specific replica bump was a good idea. |
| 3. `ml-platform`, prod, own path, model-version promotion | **REQUIRES SECOND APPROVER, with a specific named role and an attached eval-gate reference — not "any second `ml-platform` engineer"** | This is the hardest and most important case. Path ownership alone (any `ml-platform` engineer can approve) is necessary but not sufficient, because merging this PR *is* the production promotion — there's no later gate. The second approval needs to come from someone empowered to review model-quality evidence specifically (an ML lead, or whoever owns eval sign-off per Session 8.1's evaluation-gate concept), and the PR itself should reference or attach the eval result that justified the promotion, so the audit trail this session's Sub-topic 4 describes is actually present in the PR, not assumed. |
| 4. `ml-platform`, staging, own path, replica scale | **AUTO-MERGEABLE** | Same team, own path, and — critically — a replica-count change, not an image/model-version change, in a non-prod environment. This is the contrast case that shows the approval bar should track the *kind* of change and its *target environment* together, not "this team touched prod-adjacent infrastructure" as a blanket trigger. |
| 5. `data`, prod, own path + `ml-platform`'s path bundled | **BLOCKED — MUST SPLIT** | Even if the `ml-platform` edit is individually harmless, bundling it into a `data`-authored PR means `ml-platform`'s path gets whatever review the `data`-team change received, not the review `ml-platform`'s own path requires — silently weakening PR 3's protections through no fault of the model-quality reasoning itself, just through where the change happened to be filed. "Just a quick related fix" is exactly the framing that should trigger an automatic split requirement, not an exception. |
| 6. `ml-platform`, `argocd/application.yaml` | **REQUIRES SECOND APPROVER from OUTSIDE `ml-platform` — a platform/infra-owning role, not any team's own engineer** | This file defines which repository, branch, and path the agent itself trusts — Session 8.3's entire pull-based security model assumes the agent only ever syncs from a specific, reviewed source. A single team approving a change to what the agent trusts is a namespace-level decision masquerading as an infrastructure change; it needs review from whoever owns the GitOps platform itself, distinct from any individual product team's approval chain. |

## Part 2 — General rules

1. **Path ownership must be mechanical, not a matter of trust.**
   CODEOWNERS-style enforcement — where GitHub (or whatever the platform
   is) literally will not allow a PR to merge without an approving review
   from someone with standing on every path it touches — should be
   automatic. PR 2 is the test case precisely because "we trust our
   engineers not to touch other teams' paths" is a policy that works right
   up until someone well-intentioned does it anyway during an incident,
   which is exactly when the mistake is most likely and most costly.
   Mechanical enforcement doesn't require malice to be useful — it
   protects against good-faith mistakes just as much as bad-faith ones.
2. **The environment matters, but it should raise the bar together with
   the kind of change, not instead of it.** A blanket rule like "prod
   always needs two approvers, dev never does" gets PR 1 and PR 4 right by
   accident but doesn't distinguish PR 3 (an image/model-version change)
   from a hypothetical routine `ml-platform` prod replica bump — both
   would get identical treatment under an environment-only rule, even
   though the model-version promotion carries categorically different
   risk. The rule should be two-dimensional: environment sets a floor,
   and specific change types (model-artifact image bumps to prod,
   specifically) raise the bar further on top of that floor.
3. **A model-artifact image-version change targeting prod needs a named
   quality-reviewer role as its second approver, plus a required,
   structured reference to the eval result that justified the promotion
   — not just "any second pair of eyes."** Because merging is the deploy,
   the review has to substitute for everything a separate release gate
   would normally provide. A generic "requires 2 approvals" rule that
   both approvals come from within `ml-platform` doesn't actually add a
   quality check — it just doubles the number of people rubber-stamping
   the same kind of review. The PR template itself should have a required
   field for the eval-gate reference, so the audit trail lives in the PR,
   not in a separate system someone has to remember to update — this is
   Session 8.3's audit-trail argument made concrete as an actual process,
   not just a git-log side effect after the fact.
4. **PRs should never bundle changes across team ownership paths, with
   one narrow exception: genuinely shared, cross-team infrastructure
   files that don't belong to any single team's path** (e.g., a shared
   Kustomize base every environment inherits from) — and even then, that
   shared path should have its own explicit ownership and review rule
   (likely requiring approval from every team that depends on it), not be
   treated as free for whichever team happens to touch it first. PR 5's
   case — a legitimately single-team change with an unrelated other
   team's edit tacked on for convenience — has no legitimate exception;
   it should be blocked and the author asked to split it, every time.
5. **Any change to `argocd/application.yaml`, `CODEOWNERS`, or branch
   protection settings needs review from a role that sits above any
   single product team — a platform or infra-owning role — regardless of
   which team proposes the change.** No team, including `ml-platform`
   even though it's the team most often touching prod, should be able to
   single-handedly redefine what the GitOps agent trusts as its source of
   truth. This directly extends Session 8.3's push-vs-pull argument: the
   whole reason pull-based deployment shrinks attack surface is that the
   agent only ever pulls from one specific, reviewed source — a change to
   *what that source is* is the one category of change in this entire
   repo capable of undermining that guarantee for every team at once, not
   just the team that made the change.

## Part 3 — Repo structure alone vs. RBAC layered on top

1. **Directory structure and CODEOWNERS alone cannot express PR 3's
   requirement.** They can mechanically enforce *who* is allowed to
   approve a change to a given path — which solves PR 2, PR 5, and PR 6's
   core problem — but they have no concept of *what kind of change* is
   being made within a path a team already owns. `ml-platform` owns
   `environments/prod/ml-platform/answer-svc.yaml` in full; CODEOWNERS
   alone can't distinguish "the replica count changed" (PR 4's shape, low
   risk) from "the image version changed" (PR 3's shape, needs an
   eval-gate reference and a named quality-reviewer role) because both
   are just "an approved edit to a path this team owns." That distinction
   requires either a CI check that inspects the diff and requires an
   additional label/approval when specific fields change, or a genuinely
   separate approval workflow layered on top of plain CODEOWNERS — repo
   structure sets the floor, but it can't express content-sensitive
   policy on its own.
2. **A compromised `data`-team account, under this policy, is limited to:
   merging changes to `environments/*/data/*` (their own path, across all
   three environments) and nothing else** — every other path is protected
   by CODEOWNERS regardless of what the compromised account attempts to
   open a PR against; the PR simply can't merge without an approval from
   someone with standing on that other path, which the attacker doesn't
   have. The one gap worth naming explicitly: if `data`'s own path
   includes a shared/coupled file from Part 2's narrow exception (a
   cross-team Kustomize base, for instance), a compromised `data` account
   *could* still affect other teams through that shared path — which is
   exactly why that exception needs its own explicit, stricter,
   every-dependent-team-approves rule rather than inheriting `data`'s
   normal one-approver bar. That's not a flaw in the overall policy; it's
   the reason Part 2's rule 4 calls out the shared-file case as needing
   separate treatment instead of pretending it doesn't exist.
