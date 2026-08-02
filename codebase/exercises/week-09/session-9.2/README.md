# Exercise: Account-Vending Guardrail Checker

**Session:** 9.2 — Landing Zones & Account Structure
**Format:** Self-paced, stdlib-only Python — no real cloud account needed.

## The idea

This chapter's whole point is that a landing zone is infrastructure as code
applied one layer up — instead of declaring what one VPC should look like,
it declares what every account in a given Organizational Unit is required
to look like. This exercise has you build the compliance-checking half of
that: a small script that takes an `org_structure.json` (which OU each
account belongs to, and each OU's required guardrails) and an
`account_configs.json` (each account's actual, observed settings) and
reports every account that violates its OU's required guardrails, plus
every **shadow account** — one that exists but was never placed in any OU
at all, meaning the landing zone's account-vending process never vetted it.

## Files

- `org_structure.json` — the landing zone's declared structure: four
  Organizational Units (`Production`, `Sandbox`, `SharedServices`,
  `GPUTraining`), each with its own required guardrails, and a map of which
  OU every known account belongs to.
- `account_configs.json` — the actual, observed configuration of every
  account that currently exists — including one account that doesn't
  appear anywhere in `org_structure.json`'s account list at all.
- `guardrail_checker.py` — the script you'll complete. It loads both files,
  applies the compliance logic, and prints a report. Three `TODO` functions
  are left for you to fill in; loading, CLI parsing, and report printing
  are done for you.

## Your task

Open `guardrail_checker.py` and complete the three `TODO` functions:

1. `find_shadow_accounts(org_structure, account_configs)` — return a sorted
   list of account names that exist in `account_configs.json` but were
   never placed in any OU in `org_structure.json` at all.
2. `check_account_guardrails(account_name, org_structure, account_configs)`
   — return a list of reason strings for every guardrail this account's OU
   requires that the account's actual config doesn't satisfy (missing key,
   or explicitly `false`).
3. `build_compliance_report(org_structure, account_configs)` — combine the
   two functions above into one report: a dict of `{account_name: [reasons]}`
   for every account with at least one violation, plus the shadow-account
   list.

Once all three are implemented, running:

```
python guardrail_checker.py org_structure.json account_configs.json
```

should print a full compliance report.

## Sample output (from the reference solution)

```
$ python guardrail_checker.py org_structure.json account_configs.json
Landing Zone Guardrail Compliance Report
=========================================
Accounts known to the landing zone: 7
Accounts with guardrail violations: 4
Shadow accounts (never vetted):     1

Guardrail Violations:
  [api-prod] (OU: Production)
    - missing or disabled required guardrail 'centralized_logging' (OU 'Production' requires it)
  [gpu-training-pool] (OU: GPUTraining)
    - missing or disabled required guardrail 'network_isolated' (OU 'GPUTraining' requires it)
  [shared-logging] (OU: SharedServices)
    - missing or disabled required guardrail 'mfa_enforced' (OU 'SharedServices' requires it)
  [team-b-sandbox] (OU: Sandbox)
    - missing or disabled required guardrail 'centralized_logging' (OU 'Sandbox' requires it)

Shadow Accounts (exist, but never placed in any OU):
  [demo-gpu-personal-card] -- not vetted by account vending at all
```

Notice that `payments-prod`, `team-a-sandbox`, and `shared-networking-hub`
don't appear in the violations list at all — they satisfy every guardrail
their OU requires, so there's nothing to report for them. And
`demo-gpu-personal-card` never gets guardrail-checked at all — it isn't in
any OU, so there's no requirement to check it against, which is exactly
what makes it dangerous: nobody defined what it was supposed to look like,
so nothing can even flag it as wrong, only as *unaccounted for*.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-09/session-9.2/`](../../solutions/week-09/session-9.2/)
— run the reference `guardrail_checker.py` against the same files and
confirm your output matches exactly.

## Verifying it actually runs

```
python -m py_compile guardrail_checker.py
python guardrail_checker.py org_structure.json account_configs.json
```

The first command should produce no output (syntactically valid). The
second should print the full report above once your three `TODO`s are
implemented — no stack traces.
