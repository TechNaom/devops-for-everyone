# Project README: Scaling a Landing Zone from 3 to 30 AI Teams

## Files

- `scenario.md` — the company's current 3-team, informal landing zone, and
  what needs to be designed before 27 more AI teams arrive. Read this
  first.
- `current_org_structure.json` / `current_account_configs.json` — the
  landing zone as it actually exists today, so you can run the existing
  guardrail checker against it directly and see the shadow account it
  already produced.
- `guardrail_checker.py` — the Core exercise's reference solution, copied
  here so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: design the OU structure,
  guardrail-per-OU policy, and account-vending SLA for 30-team scale, plus
  decide what to do about the shadow account that already exists.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python guardrail_checker.py current_org_structure.json current_account_configs.json
Landing Zone Guardrail Compliance Report
=========================================
Accounts known to the landing zone: 4
Accounts with guardrail violations: 0
Shadow accounts (never vetted):     1

Guardrail Violations: none -- every known account satisfies its OU's guardrails.

Shadow Accounts (exist, but never placed in any OU):
  [team-charlie-personal-gpu-demo] -- not vetted by account vending at all
```

The whole point of this project: the current landing zone's four *known*
accounts are all clean — zero guardrail violations. That clean report is
exactly what makes the shadow account dangerous: a security reviewer
skimming only the violations count would see "0" and assume everything is
fine, missing the one account that was never even in scope to check in the
first place. Designing a landing zone that scales to 30 teams without
producing 30 more of these is the task.

## How to work through it

1. Run `guardrail_checker.py` yourself against both given JSON files and
   read the output.
2. Read `scenario.md` in full.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — the OU
   structure (Part 1), the guardrail policy (Part 2), the account-vending
   SLA (Part 3), and what to do about the existing shadow account (Part 4).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -m py_compile guardrail_checker.py
python guardrail_checker.py current_org_structure.json current_account_configs.json
python -c "import json; json.load(open('current_org_structure.json')); json.load(open('current_account_configs.json'))"
```
