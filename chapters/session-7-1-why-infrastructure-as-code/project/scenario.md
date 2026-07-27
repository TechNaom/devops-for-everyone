# Scenario: A Drift-Detection & Alerting Policy for a Shared GPU Cluster

## The cluster

A platform team runs a shared GPU cluster serving two tenants,
`vision` and `nlp`. Its declared infrastructure
(`gpu_cluster_declared.json`) covers eight resources: a GPU node pool per
tenant, an H100 quota request for the NLP team, a security group per
tenant, a checkpoint storage bucket per tenant, and one shared monitoring
alarm.

A monthly job runs the Core exercise's `drift_detector.py` against
`gpu_cluster_declared.json` and `gpu_cluster_observed.json` (both included
in this project directory). Run it yourself first:

```
python drift_detector.py gpu_cluster_declared.json gpu_cluster_observed.json
```

You should see **7 findings: 1 added, 0 removed, 6 modified** — 3 tagged
`DANGEROUS` and 4 tagged `COSMETIC` by the Core exercise's existing
`classify_severity` rules. Read every finding before continuing.

## The problem this project asks you to solve

The Core exercise's `classify_severity` function only knows about four
specific rules: a flipped `public_read`, a newly-open `0.0.0.0/0` CIDR, a
newly-open port 22, and a missing required tag. Look closely at the
`COSMETIC`-tagged findings in this scenario's report:

- `gpu-pool-nlp-h100`'s `spot` field flipped from `false` to `true` —
  the NLP team's H100 pool is now running on **spot capacity**, which can
  be reclaimed by the cloud provider with little warning. For a
  long-running training job, that's a real risk the current rules don't
  catch at all.
- `gpu-quota-us-east-h100`'s `requested_count` doubled from 8 to 16 — the
  NLP team's H100 **quota request itself** changed, with no
  corresponding change anywhere else in the file. Is that a legitimate,
  already-approved increase that just hasn't been reflected in
  `declared_infra.json` yet, or a request nobody reviewed? The report
  alone can't tell you — but it's clearly not "cosmetic" either.
- `alarm-shared-gpu-utilization`'s `threshold` dropped from 90 to 75 —
  arguably a *safer* change (the alarm now fires sooner), but it's still
  a live production alerting threshold that changed with no corresponding
  ticket or PR that the report can see.
- `bucket-vision-checkpoints`'s `description` field changed wording only —
  genuinely, harmlessly cosmetic; nothing about behavior, security, or
  cost changed.

Meanwhile `bucket-nlp-checkpoints` losing its `cost-center` tag (with
`public_read` unchanged) is tagged `DANGEROUS` by the existing rules —
the same severity as `sg-nlp-serving` gaining port 22 open on a
tenant-facing security group, which is a live, currently-exploitable
network exposure. Are those really the same severity?

## What you're designing

A **drift-detection and alerting policy** — a concrete answer to "when
this monthly job finds a finding like each of the ones above, what
actually happens next, and who is responsible for deciding that." Not new
code (though you're welcome to sketch rule changes to
`classify_severity` if you want) — a **written policy**, reasoned through
category by category, that a real on-call rotation could follow without
having to re-litigate the judgment call every time a similar finding
shows up.
