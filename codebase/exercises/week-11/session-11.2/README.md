# Exercise: Secrets Sprawl Auditor

**Session:** 11.2 — Secrets Management
**Format:** Self-paced, stdlib-only Python — no real vault, cloud account, or API key needed.

## The idea

This chapter's whole point is that secrets sprawl is structural, not a
discipline failure — and fixing it starts with actually being able to see
it. This exercise hands you `secrets_inventory.json`, a fixture simulating
15 secrets across a mid-size org — a mix of LLM API keys, database
credentials, cloud IAM keys, a publishing token, and a webhook secret,
some properly vaulted and some scattered across committed `.env` files,
hardcoded strings, and echoed CI logs. Your job is to turn that raw
inventory into the three concrete things this chapter is about: a sprawl
audit, a per-secret blast-radius calculation, and a rotation-risk report.

## Files

- `secrets_inventory.json` — 15 simulated secrets. Each has a
  `secret_id`, `name`, `secret_type`, `location` (`"vault"`,
  `"env_file_committed"`, `"hardcoded_in_code"`, or `"ci_log_echoed"`),
  `scope` (a list of service names, or `["*"]` meaning unscoped),
  `last_rotated_days_ago` (can be `null`, meaning never rotated), `leaked`
  (bool), and `monthly_cost_usd_if_abused` (relevant for LLM API keys and
  other billable credentials).
- `audit_secrets.py` — the script you'll complete. It loads the fixture,
  prints a sprawl and rotation report, and (optionally) a blast-radius
  breakdown for one secret. Three `TODO` functions are left for you;
  loading and report printing are done for you.

## Your task

Open `audit_secrets.py` and complete the three `TODO` functions:

1. `find_sprawl_violations(secrets)` — return every secret whose
   `location` is not `"vault"`, sorted by `secret_id` — the concrete,
   countable version of Sub-topic 1's structural-sprawl argument.
2. `compute_blast_radius(secrets, secret_id)` — look up one secret by ID
   and report whether its scope is unbounded (`["*"]`), which services are
   at risk, and how much monthly spend is at risk if it's abused — the
   mechanical version of Sub-topic 4's scoping argument.
3. `rotation_risk_report(secrets, max_days=90)` — return every secret
   that's leaked, never rotated, or rotated more than `max_days` ago,
   sorted with leaked secrets first and "never rotated" ranked worse than
   any specific number of days — the concrete version of Sub-topic 3's
   "no rotation plan means unbounded blast radius" argument.

Once all three are implemented, running:

```
python audit_secrets.py secrets_inventory.json
python audit_secrets.py secrets_inventory.json --blast-radius sec-001
```

should print a full sprawl and rotation report, and — with
`--blast-radius` — the blast-radius breakdown for one specific secret.

## Sample output (from the reference solution)

```
$ python audit_secrets.py secrets_inventory.json
Secrets Sprawl Report
======================
Total secrets tracked: 15
Outside the vault:     8 (53.3%)
```

Over half the fixture's secrets live outside the vault — in committed
`.env` files, hardcoded in source, or echoed into CI logs — none of it by
anyone's explicit decision, exactly the structural sprawl argument made
concrete.

```
$ python audit_secrets.py secrets_inventory.json --blast-radius sec-001

Blast Radius: sec-001
========================
Name:              prod-openai-api-key
Type:              llm_api_key
Leaked:            True
Unbounded scope:   True
Services at risk:  ALL SERVICES (unscoped)
Monthly cost at risk if abused: $48,000
```

`sec-001` is the fixture's worst case on purpose: leaked, never rotated,
living in a committed `.env` file, and scoped to every service in the org
— the combination this chapter's lesson argues turns a leak into an
incident with unbounded blast radius instead of a two-minute non-event.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-11/session-11.2/`](../../solutions/week-11/session-11.2/)
— run the reference `audit_secrets.py` against the same
`secrets_inventory.json` and confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile audit_secrets.py
python audit_secrets.py secrets_inventory.json
python audit_secrets.py secrets_inventory.json --blast-radius sec-001
python audit_secrets.py secrets_inventory.json --blast-radius sec-999
```

The first command should produce no output (syntactically valid). The
next two should print a full report (and a blast-radius breakdown) once
your three `TODO`s are implemented — no stack traces. The last one (a
secret ID that doesn't exist) should print `No secret found with id
sec-999.` instead of crashing.
