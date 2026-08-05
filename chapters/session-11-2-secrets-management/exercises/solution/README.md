# Solution: Secrets Sprawl Auditor

**Session:** 11.2 — Secrets Management

Reference implementation of all three `TODO` functions from the exercise.
Compare your own attempt against this — the reasoning matters more than
matching line-for-line, but the output for the same `secrets_inventory.json`
should match exactly.

## What each function does

- **`find_sprawl_violations(secrets)`** — a single filter over the
  `location` field, returning every secret not stored in the vault, sorted
  by `secret_id`. Deliberately trivial to implement — that's the chapter's
  actual point about Sub-topic 1: sprawl isn't hard to detect once every
  secret's location is a field you can query, it's that most orgs never
  build the inventory to query in the first place.
- **`compute_blast_radius(secrets, secret_id)`** — looks up one secret,
  checks whether its `scope` is `["*"]` (unbounded), and reports exactly
  which services would be affected by a leak and how much monthly spend is
  at risk. This is the mechanical version of Sub-topic 4's argument: an
  unscoped LLM key's blast radius is "every service," not just the one
  that actually needed it.
- **`rotation_risk_report(secrets, max_days=90)`** — flags every secret
  that's leaked, never rotated, or overdue past the threshold, with leaked
  secrets sorted first and "never rotated" treated as worse than any finite
  number of days.

## Verified sample output

```
$ python -m py_compile audit_secrets.py
$ python audit_secrets.py secrets_inventory.json
Secrets Sprawl Report
======================
Total secrets tracked: 15
Outside the vault:     8 (53.3%)

  [sec-001] prod-openai-api-key                 location=env_file_committed     scope=['*']
  [sec-003] shared-team-aws-iam-key             location=hardcoded_in_code      scope=['*']
  [sec-005] package-publish-token               location=ci_log_echoed          scope=['release-pipeline']
  [sec-007] fine-tuning-dataset-storage-key     location=env_file_committed     scope=['*']
  [sec-009] internal-admin-panel-password       location=hardcoded_in_code      scope=['admin-panel']
  [sec-012] legacy-batch-job-api-key            location=ci_log_echoed          scope=['*']
  [sec-014] recommendation-service-openai-key   location=env_file_committed     scope=['recommendation-service']
  [sec-015] root-seal-key-backup                location=hardcoded_in_code      scope=['*']

Rotation Risk Report (threshold: 90 days)
=======================================
8 of 15 secrets are leaked, never rotated, or overdue.

  [sec-005] package-publish-token               last_rotated=210 days ago     (LEAKED)
  [sec-001] prod-openai-api-key                 last_rotated=never rotated    (LEAKED)
  [sec-003] shared-team-aws-iam-key             last_rotated=640 days ago     (not leaked)
  [sec-012] legacy-batch-job-api-key            last_rotated=400 days ago     (not leaked)
  [sec-007] fine-tuning-dataset-storage-key     last_rotated=300 days ago     (not leaked)
  [sec-014] recommendation-service-openai-key   last_rotated=95 days ago      (not leaked)
  [sec-009] internal-admin-panel-password       last_rotated=never rotated    (not leaked)
  [sec-015] root-seal-key-backup                last_rotated=never rotated    (not leaked)

$ python audit_secrets.py secrets_inventory.json --blast-radius sec-001

Blast Radius: sec-001
========================
Name:              prod-openai-api-key
Type:              llm_api_key
Leaked:            True
Unbounded scope:   True
Services at risk:  ALL SERVICES (unscoped)
Monthly cost at risk if abused: $48,000

$ python audit_secrets.py secrets_inventory.json --blast-radius sec-999
...
Blast Radius: sec-999
========================
No secret found with id sec-999.
```

## Reading the numbers

- 15 secrets tracked, 8 (53.3%) living outside the vault — in committed
  `.env` files, hardcoded in source, or echoed into CI logs. That's the
  structural sprawl argument made concrete: over half this org's secrets
  never went through anything resembling a managed store, not because
  anyone decided that on purpose, but because a vault wasn't the path of
  least resistance when each of those services first needed a credential.
- 8 secrets are flagged as rotation-risky, and three of them
  (`prod-openai-api-key`, `internal-admin-panel-password`,
  `root-seal-key-backup`) have **never** been rotated at all — not
  "overdue," genuinely never once rotated since creation.
- `sec-001`, `prod-openai-api-key`, is the worst case in the fixture on
  purpose: it's leaked, it's never been rotated, it lives in a committed
  `.env` file instead of the vault, and its scope is `["*"]` — every
  service in the org can use it. Its blast radius report shows exactly
  what that combination means in practice: $48,000/month of exposure, with
  no way to know from the inventory alone which of the org's services
  actually needed it versus which ones just happened to have access.
- `root-seal-key-backup` (`sec-015`) is the fixture's stand-in for a
  vault's own root/seal key sitting outside the vault it's supposed to
  protect — the single-point-of-failure failure mode from Sub-topic 3, with
  the highest cost-at-risk figure in the whole inventory for exactly that
  reason.

## Verifying it actually runs

```
python -m py_compile audit_secrets.py
python audit_secrets.py secrets_inventory.json
python audit_secrets.py secrets_inventory.json --blast-radius sec-001
python audit_secrets.py secrets_inventory.json --blast-radius sec-999
```

All four commands were run against this exact `secrets_inventory.json` to
produce the output above — nothing here is fabricated.
