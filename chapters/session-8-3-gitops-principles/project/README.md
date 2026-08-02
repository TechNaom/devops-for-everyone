# Project README: RBAC and Repo-Structure Policy for a Multi-Team GitOps Setup

## Files

- `repo-layout.txt` — the directory structure of `deploy-repo`, the single
  GitOps repository three teams share, with paths that encode both team
  ownership and target environment. Read this first.
- `scenario.md` — six pull requests against `deploy-repo`, including the
  model-version promotion PR the whole project centers on. Read this
  second.
- `pr3-model-promotion-desired-state.json` / `prod-cluster-state.json` —
  the exact declared/observed state pair for PR 3, so you can run the
  reconciliation simulator yourself and see precisely what the agent does
  the instant that PR merges.
- `reconcile.py` — Session 8.3's Core-exercise reference solution, copied
  here so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: decide each of the six
  PRs, then generalize into rules that would hold for PRs you haven't
  seen yet.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python reconcile.py pr3-model-promotion-desired-state.json prod-cluster-state.json
GitOps Reconciliation Plan
===========================

~ UPDATE (1)
  answer-svc
      image: declared='answer-svc:v2.5.0' but observed='answer-svc:v2.4.1'

(no-op -- already reconciled: 1 deployment(s))
---------------------------
Total actions: 1  |  CREATE: 0  |  DELETE: 0  |  UPDATE: 1
```

The whole point of this project: there is no step between "this PR
merges" and "this exact action happens in production" — no separate
`kubectl apply`, no second human clicking deploy. Whatever safety a model
promotion needs has to be designed entirely into the pull request review
process itself, before the merge button is ever clicked. Designing that
policy, in writing — who can approve it, what evidence the PR has to
carry, and how it differs from an ordinary prod change from the same
team — is the task.

## How to work through it

1. Read `repo-layout.txt` to understand how the repo is structured across
   teams and environments.
2. Read `scenario.md` in full, including all six pull requests.
3. Run `reconcile.py` yourself against PR 3's data and confirm you get the
   output above.
4. Fill in every `___FILL_ME___` in `policy-worksheet.md` — the per-PR
   table (Part 1), the general rules (Part 2), and the repo-structure-vs-
   RBAC reasoning (Part 3).
5. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile reconcile.py
python reconcile.py pr3-model-promotion-desired-state.json prod-cluster-state.json
python -c "import json; json.load(open('pr3-model-promotion-desired-state.json')); json.load(open('prod-cluster-state.json'))"
```
