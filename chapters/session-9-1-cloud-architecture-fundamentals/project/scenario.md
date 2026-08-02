# Scenario: Account and IAM Boundary Design for an AI Platform

A company's AI platform started as a weekend prototype in a single AWS
account, with a single IAM role — `platform-admin-role` — attached to
every compute resource because it was faster than working out what each
service actually needed. Eighteen months later, that prototype is the
company's production platform, still running in that same single account,
with that same single role attached to everything. Nobody ever circled
back.

## The current resource inventory

| Resource | What it is | Publicly reachable? | Attached role |
|---|---|---|---|
| `notebook-env-shared` | A shared Jupyter notebook environment data scientists log into directly over a public IP | **Yes** | `platform-admin-role` |
| `training-cluster-node-1` | A training compute node | No | `platform-admin-role` |
| `serving-api-i-01` | The production model-serving API | **Yes** | `platform-admin-role` |
| `ci-runner-vm` | The CI/CD pipeline's runner | No | `platform-admin-role` |
| `model-artifacts-bucket` | Trained model checkpoints | No | (none directly) |
| `customer-pii-bucket` | Customer personal data used for support features | No | (none directly) |
| `training-dataset-bucket` | Training datasets | No | (none directly) |
| `prod-rds-db` | The production application database | No | (none directly) |
| `prod-eks-cluster` | The Kubernetes cluster serving requests | No | (none directly) |

`platform-admin-role` grants `s3:*`, `ec2:*`, `eks:*`, and `rds:*`, every
one scoped to resources `["*"]` — every action, on every resource, for
every one of these four services, all in one role.

## What this actually means, measured

Run this project's copy of the blast-radius analyzer from Session 9.1's
Core exercise against `current-iam-landscape.json` — the same tool, the
same three functions, applied to a bigger, messier account:

```
python blast_radius.py current-iam-landscape.json notebook-env-shared
```

The blast radius from `notebook-env-shared` — a shared Jupyter box that's
directly reachable from the public internet, used daily by every data
scientist on the team — is **every other resource in the account**: the
customer PII bucket, the training datasets, the production database, the
production EKS cluster, the serving API instance, the CI runner, all of
it. The network story doesn't even need to be bad here — a phished data
scientist's session, a vulnerable Jupyter extension, a leaked notebook
token, anything that gets an attacker code execution on that one publicly
reachable box, and the account's IAM structure does the rest of the work
for them.

## The task

The Core exercise's checker only *measures* blast radius against whatever
account structure already exists — it can't fix the structure itself.
This project asks you to design what should replace it: a set of account
and IAM boundaries such that compromising any *one* of these resources no
longer means compromising *all* of them. That means deciding which
resources genuinely need to be isolated from which others, what a
properly scoped role looks like for each function (data science,
training, serving, CI/CD), and whether isolation should happen at the
IAM-role level, the account level, or both — a preview of Session 9.2's
landing-zone material, which builds the full multi-account pattern this
project only sketches the reasoning for.
