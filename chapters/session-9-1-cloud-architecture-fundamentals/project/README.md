# Project README: Account and IAM Boundary Design for an AI Platform

## Files

- `scenario.md` — the current single-account, single-role AI platform
  setup and its nine-resource inventory. Read this first.
- `current-iam-landscape.json` — the same shape of data as the Core
  exercise's `iam_landscape.json`, sized up to this project's full
  scenario, so you can run the blast-radius analyzer against it directly.
- `blast_radius.py` — the Core exercise's reference solution, copied here
  so you can run it directly against this project's own data.
- `boundary-worksheet.md` — the file you complete: a boundary decision
  per resource, then general rules that would generalize past this
  scenario's specific nine resources.
- `boundary-solution.md` — full reasoning and a model design, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python blast_radius.py current-iam-landscape.json notebook-env-shared
...
3. Blast radius if 'notebook-env-shared' is compromised
===================================================
  -> ci-runner-vm
  -> customer-pii-bucket
  -> model-artifacts-bucket
  -> prod-eks-cluster
  -> prod-rds-db
  -> serving-api-i-01
  -> training-cluster-node-1
  -> training-dataset-bucket
```

Every single other resource in the account is reachable from one shared
Jupyter notebook environment that's directly exposed to the public
internet. That's the whole problem in one command's output — designing
the account and role boundaries that would shrink this to something close
to zero, without breaking any team's actual workflow, is the task.

## How to work through it

1. Run `blast_radius.py` yourself against a few different starting
   resources and read the output — compare `notebook-env-shared`'s blast
   radius to `ci-runner-vm`'s.
2. Read `scenario.md` in full, including the resource inventory table.
3. Fill in every `___FILL_ME___` in `boundary-worksheet.md` — both the
   per-resource table (Part 1) and the general rules (Parts 2–3).
4. Compare against `boundary-solution.md` — it's full reasoning, not just
   a table of answers, and the comparison itself (where did your
   reasoning agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile blast_radius.py
python blast_radius.py current-iam-landscape.json notebook-env-shared
python blast_radius.py current-iam-landscape.json ci-runner-vm
python -c "import json; json.load(open('current-iam-landscape.json'))"
```
