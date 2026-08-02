# Scenario: RBAC and Repo-Structure Policy for a Multi-Team GitOps Setup

Three teams — `ml-platform` (owns `answer-svc` and `reranker-svc`, the
model-serving deployments), `web` (owns `web-frontend`), and `data` (owns
`batch-worker`) — share one Kubernetes cluster and one GitOps deploy
repository, `deploy-repo`. A single in-cluster agent (ArgoCD) watches that
one repository and reconciles the cluster to match whatever's merged to
the branch it syncs from — see [`repo-layout.txt`](repo-layout.txt) for
the exact directory structure: every deployment's declared state lives at
a path that encodes both which team owns it and which environment
(`dev`/`staging`/`prod`) it targets.

This is Session 8.3's push-vs-pull argument taken to its logical
conclusion: because the agent pulls from Git and applies changes itself,
**merging a pull request *is* the deploy** — there is no separate `kubectl
apply` step, no human running a deploy command after the fact. Which means
the entire safety model for what can reach production collapses into one
question: **who can merge what, to which path, under what conditions?**
That's a Git-permissions and code-review design problem, not an
infrastructure problem — and it's exactly the kind of judgment this
project asks you to exercise.

## Six pull requests against `deploy-repo`

| # | Author's team | Path(s) touched | What it does |
|---|---|---|---|
| 1 | `web` | `environments/dev/web/web-frontend.yaml` | Routine image bump for the web team's own service, in `dev`. |
| 2 | `web` | `environments/prod/ml-platform/answer-svc.yaml` | A `web` engineer, debugging a cross-team issue, opens a PR editing `ml-platform`'s prod deployment directly — bumping `answer-svc`'s replica count to handle load *they* diagnosed, without looping in `ml-platform`. |
| 3 | `ml-platform` | `environments/prod/ml-platform/answer-svc.yaml` | A model-version promotion — `answer-svc`'s image bumps from `v2.4.1` to `v2.5.0` in **prod**. Run [`reconcile.py`](reconcile.py) yourself against [`pr3-model-promotion-desired-state.json`](pr3-model-promotion-desired-state.json) and [`prod-cluster-state.json`](prod-cluster-state.json) to see exactly what the agent does the moment this PR merges — merging *is* the promotion. |
| 4 | `ml-platform` | `environments/staging/ml-platform/reranker-svc.yaml` | A routine replica-count scale-up for `reranker-svc`, in `staging` only. |
| 5 | `data` | `environments/prod/data/batch-worker.yaml` **and** `environments/prod/ml-platform/answer-svc.yaml` | A single PR that bundles a routine `data`-team change with an edit to `ml-platform`'s prod `answer-svc.yaml` — the author says it's "just a quick related fix" bundled in to save time. |
| 6 | `ml-platform` | `argocd/application.yaml` | A PR changing the ArgoCD `Application` manifest itself — the file that tells the agent *which* repository, branch, and path to sync from in the first place. |

```
python reconcile.py pr3-model-promotion-desired-state.json prod-cluster-state.json
```

```
GitOps Reconciliation Plan
===========================

~ UPDATE (1)
  answer-svc
      image: declared='answer-svc:v2.5.0' but observed='answer-svc:v2.4.1'

(no-op -- already reconciled: 1 deployment(s))
---------------------------
Total actions: 1  |  CREATE: 0  |  DELETE: 0  |  UPDATE: 1
```

Notice there is no "are you sure" step here — the moment PR 3 merges, this
`UPDATE` is exactly what happens on the agent's very next reconciliation
pass, automatically. Whatever gate is supposed to exist for a model
promotion to prod has to live entirely inside the pull request review
process itself — there's no later checkpoint to catch a mistake once the
merge button is clicked.

## What makes each PR a genuinely different case

- **PR 1** is the easy case — a team modifying its own service, in a
  low-stakes environment. A policy this permissive for everything would be
  reckless; a policy this restrictive for *this specific case* would be
  needless friction.
- **PR 2** is a boundary violation — a `web` engineer editing
  `ml-platform`'s prod deployment, no matter how well-intentioned. Path
  ownership exists precisely to prevent this, regardless of whether the
  change itself is technically correct.
- **PR 3** is the case this whole project centers on — a model-artifact
  promotion straight to prod, from the team that legitimately owns the
  service, through the front door. Deciding what gate this specific kind
  of change needs — beyond whatever gate a routine `ml-platform` prod
  change would get — is the hardest and most important part of the
  worksheet.
- **PR 4** is routine, in-team, and non-prod — useful as a contrast to PR
  3: does *every* `ml-platform` change need the same scrutiny, or does the
  target environment and the kind of change both matter?
- **PR 5** is a bundling problem — even if both underlying changes are
  individually fine, one PR touching two different teams' ownership paths
  makes review and blame attribution harder, and quietly lets a
  `data`-owned PR carry an `ml-platform` change past whatever review
  `ml-platform`'s path alone would have required.
- **PR 6** is the highest-stakes case in the whole scenario, and it's easy
  to miss why: `argocd/application.yaml` doesn't declare a deployment at
  all — it declares *which repository and branch the agent trusts in the
  first place*. Session 8.3's whole pull-based security argument rests on
  the agent only ever pulling from a specific, reviewed source — a change
  to *that* file is a change to what "the source of truth" even means,
  and deserves scrutiny beyond anything a normal deployment change gets.
