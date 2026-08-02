# Solution: IAM Policy Blast-Radius Analyzer

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_overbroad_grants(roles)` | `{role_name: [reason strings]}` for roles with at least one issue | Scans every permission block on every role. Flags an action that's exactly `"*"`, an action ending in `":*"` (a whole-service wildcard), and a resource scope containing `"*"`. A single permission block can trigger more than one reason. |
| `find_public_exposure(resources, roles, overbroad_grants)` | A list of `{resource, role, reasons}` findings | Filters resources down to `publicly_reachable: true`, then checks each of that resource's `attached_roles` against the overbroad-grants dict from the first function — the intersection of "reachable from outside" and "carries too much power" is the actual finding. |
| `compute_blast_radius(start_id, resources, roles)` | A `set` of resource IDs (excluding the start) | Breadth-first search: from the compromised resource's attached roles, find every other resource whose ARN matches a permission's resource scope AND whose `service` field matches one of the permission's granted services. Every newly reachable resource is added to the search frontier too, so access **transitively** extends through any roles *that* resource carries. |

## Sample input / output

Given this repo's `iam_landscape.json` — a broad `dev-convenience-role`
(grants `s3:*` and `ec2:*` on `resources: ["*"]`) attached to every EC2
instance, a properly scoped `ci-deploy-role` attached to a CI runner
service account, and an unscoped-but-read-only `readonly-metrics-role`
attached to a public metrics dashboard:

```
$ python blast_radius.py iam_landscape.json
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

3. Blast radius if 'metrics-dashboard-sa' is compromised
===================================================
  No other resources are reachable through this resource's roles.
```

```
$ python blast_radius.py iam_landscape.json bastion-i-0a1
```
(same sections 1 and 2 as above, then)
```
3. Blast radius if 'bastion-i-0a1' is compromised
===================================================
  -> customer-data-bucket
  -> internal-worker-i-0b2
  -> model-artifacts-bucket
```

```
$ python blast_radius.py iam_landscape.json internal-worker-i-0b2
```
(same sections 1 and 2, then)
```
3. Blast radius if 'internal-worker-i-0b2' is compromised
===================================================
  -> bastion-i-0a1
  -> customer-data-bucket
  -> model-artifacts-bucket
```

```
$ python blast_radius.py iam_landscape.json ci-runner-sa
```
(same sections 1 and 2, then)
```
3. Blast radius if 'ci-runner-sa' is compromised
===================================================
  -> app-ecr-repo
  -> prod-eks-cluster
```

## Why each result comes out the way it does

- **`bastion-i-0a1`'s blast radius reaches two S3 buckets and the other
  EC2 instance, but nothing else.** `dev-convenience-role` grants `s3:*`
  and `ec2:*`, both scoped to `"*"` — so every resource whose `service` is
  `"s3"` or `"ec2"` is reachable in one hop. `customer-data-bucket` never
  had any role attached to it at all and is not itself publicly reachable
  — it becomes reachable purely because the *compromised instance's* role
  can read every bucket in the account, which is exactly the "network
  isolation isn't a substitute for IAM" scenario this session's lesson
  walks through. `app-ecr-repo` and `prod-eks-cluster` are **not** reached
  from `bastion-i-0a1`, because `dev-convenience-role` was never granted
  `ecr:*` or `eks:*` — the algorithm only follows permissions that
  actually exist, not "anything vaguely cloud-shaped."
- **`internal-worker-i-0b2`'s blast radius is identical in shape to
  `bastion-i-0a1`'s** (same role, `dev-convenience-role`, attached to
  both) except it reaches `bastion-i-0a1` itself instead of itself —
  showing that blast radius isn't about "is this instance exposed," it's
  about "what does the *role* let you touch," and two resources sharing
  one overly broad role share the exact same reach.
- **`metrics-dashboard-sa`'s blast radius is empty**, even though its role
  has a wildcard *resource* scope. `readonly-metrics-role` only grants
  `cloudwatch:GetMetricData` and `cloudwatch:ListMetrics` — neither action
  is a wildcard, and no resource in this account has `"service":
  "cloudwatch"`, so there's nothing in `resources` for that scope to
  match against. This is intentional: the exercise is built so that a
  wildcard *resource scope* alone, without a correspondingly broad
  *action*, doesn't automatically mean unlimited reach — it still shows up
  in the overbroad-grants report (section 1), because it's still bad
  practice, but it doesn't manufacture blast radius that isn't real.
- **`ci-runner-sa`'s blast radius is exactly its two intended targets, no
  more.** `ci-deploy-role` never appears in the overbroad-grants report at
  all — every action is scoped to a specific verb, and every resource
  scope is a specific ARN pattern, not a wildcard. This is what a properly
  least-privileged role looks like in this analyzer's output: present in
  the blast-radius section (because it does grant *some* access), absent
  from the overbroad-grants section (because that access is exactly as
  narrow as it needs to be).

## Verifying this script and its data

```
python -m py_compile blast_radius.py
python blast_radius.py iam_landscape.json
python blast_radius.py iam_landscape.json bastion-i-0a1
python blast_radius.py iam_landscape.json internal-worker-i-0b2
python blast_radius.py iam_landscape.json ci-runner-sa
```

All five commands were run against this solution to produce the output
above verbatim.
