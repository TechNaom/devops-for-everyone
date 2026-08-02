# Solution: Account-Vending Guardrail Checker

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_shadow_accounts(org_structure, account_configs)` | A sorted list of account names | A set difference: every key in `account_configs` that is NOT a key in `org_structure["accounts"]` — accounts that exist but were never placed in any OU. |
| `check_account_guardrails(account_name, org_structure, account_configs)` | A list of reason strings | Looks up the account's OU, then that OU's `required_guardrails`. For every guardrail required `True`, checks the account's actual config with `.get(name, False)` — missing entirely and explicitly `false` are treated identically, since both mean the guardrail isn't actually in effect. |
| `build_compliance_report(org_structure, account_configs)` | `{"violations": {...}, "shadow_accounts": [...]}` | Calls `find_shadow_accounts` once, then calls `check_account_guardrails` for every account `org_structure["accounts"]` knows about (shadow accounts are skipped here — there's no OU to check them against at all) and only keeps entries that have at least one violation. |

## Sample input / output

Given this repo's `org_structure.json` (four OUs — `Production`,
`Sandbox`, `SharedServices`, `GPUTraining` — each with different required
guardrails) and `account_configs.json` (seven known accounts plus one
account that was never placed in any OU):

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

## Why each finding comes out the way it does

- **`api-prod` (Production) — missing `centralized_logging`.** Production
  requires `mfa_enforced`, `centralized_logging`, and
  `no_direct_console_access` all to be `true`. `api-prod`'s config has
  `centralized_logging: false` — a real gap, and exactly the kind of thing
  that matters most in the OU with the strictest requirements.
- **`gpu-training-pool` (GPUTraining) — missing `network_isolated`.** The
  `GPUTraining` OU has a guardrail no other OU requires at all
  (`network_isolated`), because a shared GPU-training account carries risk
  the other OUs don't — pooled capacity across multiple teams' workloads on
  one account makes network isolation matter more, not less.
- **`shared-logging` (SharedServices) — missing `mfa_enforced`.** Even an
  account most engineers never touch directly still needs to satisfy its
  OU's guardrails — `SharedServices` requires MFA precisely because a
  compromised credential here has an outsized blast radius across every
  spoke account that depends on it.
- **`team-b-sandbox` (Sandbox) — missing `centralized_logging`.** `Sandbox`
  is deliberately the lightest OU (no MFA or console-access requirement),
  but it still requires centralized logging — even a low-stakes account
  needs its activity visible centrally, or an incident there is invisible
  until it's too late to matter.
- **`payments-prod`, `team-a-sandbox`, `shared-networking-hub` — no
  violations.** Each satisfies every guardrail its own OU requires, so
  none of them appear as a key in `violations` at all — an empty result
  for a specific account is a real, positive signal, not an oversight.
- **`demo-gpu-personal-card` — shadow account.** This account isn't in
  `org_structure.json`'s `accounts` map at all, so `check_account_guardrails`
  is never even called on it — there's no OU to check it against, which is
  precisely what makes a shadow account dangerous: it isn't flagged as
  *non-compliant* with anything, because nothing was ever declared for it
  to comply with. It's only visible at all because `find_shadow_accounts`
  looks for accounts that exist without asking what they should look like
  first.

## Verifying this script and its data

```
python -m py_compile guardrail_checker.py
python guardrail_checker.py org_structure.json account_configs.json
```

Both commands were run against this solution to produce the output above
verbatim.
