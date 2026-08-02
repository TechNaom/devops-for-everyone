# Exercise: IAM Policy Blast-Radius Analyzer

**Session:** 9.1 — Cloud Architecture Fundamentals
**Format:** Self-paced, stdlib-only Python — no real cloud account needed.

## The idea

This chapter's core point is that IAM, not network configuration, is the
substrate everything else in a cloud account sits on — a resource with a
perfectly locked-down network and an overly broad IAM role attached is
still fully compromised the moment that resource is. This exercise has you
build a small analyzer that reads a JSON description of an account's IAM
roles and the resources they're attached to, and answers three real
questions a security review would ask:

1. Which roles grant overly broad permissions — wildcard actions
   (`"s3:*"`, `"*"`) or a wildcard resource scope (`"*"`)?
2. Which of those overly broad roles are attached to a resource that's
   actually reachable from the public internet — the realistic entry
   point an attacker would use first?
3. If one specific resource is compromised, which *other* resources
   become reachable through the role(s) attached to it — transitively,
   following any additional roles a newly-reachable resource itself has?

## Files

- `iam_landscape.json` — one small account's worth of IAM roles and
  resources: a broad `dev-convenience-role` attached to every EC2
  instance "to make development easier," a properly scoped `ci-deploy-role`
  for a CI runner, and a read-only-but-unscoped `readonly-metrics-role`
  attached to a public metrics dashboard service account.
- `blast_radius.py` — the script you'll complete. It loads the JSON,
  applies the three checks, and prints a report. Three `TODO` functions
  are left for you to fill in; loading, CLI parsing, and report printing
  are done for you.

## Your task

Open `blast_radius.py` and complete the three `TODO` functions:

1. `find_overbroad_grants(roles)` — return a dict of `role_name -> [reason
   strings]` for every role that grants a full wildcard action (`"*"`), a
   service-wide wildcard action (`"s3:*"`, `"ec2:*"`, ...), or a wildcard
   resource scope (`"*"`).
2. `find_public_exposure(resources, roles, overbroad_grants)` — return a
   list of findings, one per (publicly-reachable resource, overbroad role
   attached to it) pair — the resources an attacker could actually reach
   *and* that carry an overly broad grant.
3. `compute_blast_radius(start_id, resources, roles)` — given one
   compromised resource, do a breadth-first search over shared roles and
   permission scopes to return every other resource reachable through it,
   including resources reachable only transitively (a resource reached in
   one hop that itself has roles opening up further access).

Once all three are implemented, running:

```
python blast_radius.py iam_landscape.json bastion-i-0a1
```

should print all three report sections with real findings.

## Sample output (from the reference solution)

```
$ python blast_radius.py iam_landscape.json bastion-i-0a1
1. Over-broad IAM grants
=========================
  Role: dev-convenience-role
    - permission grants 's3:*' -- every action within the 's3' service, likely far more than this role needs
    - permission's resource scope is '*' -- applies to every resource in the account, not just the ones this role should touch
    - permission grants 'ec2:*' -- every action within the 'ec2' service, likely far more than this role needs
  Role: readonly-metrics-role
    - permission's resource scope is '*' -- applies to every resource in the account, not just the ones this role should touch

2. Over-broad roles attached to publicly-reachable resources
===============================================================
  Resource: bastion-i-0a1  <-- publicly reachable
    Role:    dev-convenience-role
      - permission grants 's3:*' -- every action within the 's3' service, likely far more than this role needs
      - permission's resource scope is '*' -- applies to every resource in the account, not just the ones this role should touch
      - permission grants 'ec2:*' -- every action within the 'ec2' service, likely far more than this role needs
  Resource: metrics-dashboard-sa  <-- publicly reachable
    Role:    readonly-metrics-role
      - permission's resource scope is '*' -- applies to every resource in the account, not just the ones this role should touch

3. Blast radius if 'bastion-i-0a1' is compromised
===================================================
  -> customer-data-bucket
  -> internal-worker-i-0b2
  -> model-artifacts-bucket
```

Notice what happened: `bastion-i-0a1` is a low-value, publicly reachable
EC2 instance — the kind of thing nobody worries much about. But because
`dev-convenience-role` grants `s3:*` on every resource, compromising it
reaches **every S3 bucket in the account**, including one holding customer
data that has zero IAM roles or public exposure of its own. The bucket
never did anything wrong — it inherited exposure entirely through a shared
role. That's the point this exercise is built to make concrete: network
isolation and IAM are not substitutes for each other.

Try `ci-runner-sa` instead — its `ci-deploy-role` is properly scoped, so
the blast radius is limited to exactly the ECR repo and EKS cluster it
actually needs, nothing more:

```
$ python blast_radius.py iam_landscape.json ci-runner-sa
...
3. Blast radius if 'ci-runner-sa' is compromised
===================================================
  -> app-ecr-repo
  -> prod-eks-cluster
```

Run with no resource argument at all to get a full report plus the blast
radius for every publicly-reachable resource in one pass:

```
python blast_radius.py iam_landscape.json
```

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-09/session-9.1/`](../../solutions/week-09/session-9.1/)
— run the reference `blast_radius.py` against the same `iam_landscape.json`
and confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile blast_radius.py
python blast_radius.py iam_landscape.json
python blast_radius.py iam_landscape.json bastion-i-0a1
python blast_radius.py iam_landscape.json internal-worker-i-0b2
python blast_radius.py iam_landscape.json ci-runner-sa
```

The first command should produce no output (syntactically valid). The
rest should each print a full three-section report, once your three
`TODO`s are implemented — no stack traces.
