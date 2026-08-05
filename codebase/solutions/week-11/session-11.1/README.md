# Solution: CI Gate Classifier

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `severity_at_least(severity, min_severity)` | `True`/`False` | Compares `SEVERITY_ORDER[severity] >= SEVERITY_ORDER[min_severity]` — a simple lookup-table comparison, not a string comparison (which would sort `"high"` before `"low"` alphabetically and get the ordering wrong). |
| `classify_finding(finding, policy)` | `"block"` or `"advisory"` | Three rules, checked in order, first match wins: (1) always-block categories (secrets) block outright; (2) SCA (`trivy`) findings block only on the configured severity **and** an available fix; (3) everything else blocks only if the rule is curated, severity clears the bar, **and** the finding is net-new. |
| `evaluate_gate(findings, policy)` | `{"blocking": [...], "advisory": [...], "status": "BLOCKED"/"PASS"}` | One pass over `findings`, sorting each into a list based on `classify_finding()`'s verdict, then `status` is `"BLOCKED"` if the blocking list is non-empty. |

## Sample input / output

Given this repo's `findings.json` (12 findings across `gitleaks`, `semgrep`, and `trivy` on one pull request) and `policy.json`, the full run:

```
$ python -m py_compile gate_check.py
$ python gate_check.py findings.json policy.json
Pull request: PR-4821: add bulk order export to checkout-api

Blocking findings (5):
============================================================
  [F1] gitleaks  hardcoded-secret         severity=critical  net_new=True  src/config/test_fixtures.py
  [F2] semgrep   sql-injection            severity=high      net_new=True  src/orders/repository.py
  [F5] trivy     known-cve                severity=critical  net_new=True  requirements.txt
  [F9] gitleaks  hardcoded-secret         severity=critical  net_new=False archive/old_script.py
  [F11] semgrep   eval-user-input          severity=critical  net_new=True  src/reports/builder.py

Advisory findings (7):
============================================================
  [F3] semgrep   command-injection        severity=medium    net_new=True  scripts/deploy.py
  [F4] semgrep   insecure-deserialization severity=high      net_new=False src/legacy/cache.py
  [F6] trivy     known-cve                severity=high      net_new=False requirements.txt
  [F7] semgrep   code-style               severity=low       net_new=True  src/utils/helpers.py
  [F8] semgrep   weak-crypto              severity=medium    net_new=True  src/auth/tokens.py
  [F10] trivy     known-cve                severity=critical  net_new=True  requirements.txt
  [F12] semgrep   xss                      severity=medium    net_new=True  templates/render.py

Gate verdict
============================================================
Status: BLOCKED
(5 finding(s) must be resolved before this PR can merge.)
```

Both commands were run against this solution to produce the output above verbatim.

## Why each finding lands where it does

Walk through every finding and the exact rule that decided it:

- **F1 (`hardcoded-secret`, net-new)** — blocks under Rule 1 (always-block category). Net-new here, but that's not why it blocks.
- **F2 (`sql-injection-fstring`, high, net-new)** — blocks under Rule 3: curated rule, severity clears the `high` bar, and it's net-new.
- **F3 (`command-injection-shell-true`, medium, net-new)** — advisory. It's in the curated list and net-new, but `medium` doesn't clear the policy's `min_blocking_severity` of `high`. This is deliberate: being on the curated list is necessary but not sufficient — severity still has to clear the bar independently.
- **F4 (`insecure-deserialization`, high, NOT net-new)** — advisory, even though it's curated and high severity, because `is_net_new` is `False`. This is the net-new rule doing its job: a pre-existing finding this PR didn't introduce doesn't get to block this PR.
- **F5 (`known-cve`, critical, fix available)** — blocks under Rule 2: exact configured SCA severity (`critical`) and `fix_available` matches the policy's requirement (`True`).
- **F6 (`known-cve`, high)** — advisory. Severity is `high`, not `critical`, so it never even reaches the fix-available check.
- **F7 (`unused-import`, low)** — advisory. Not in the curated list at all.
- **F8 (`md5-hash-usage`, medium)** — advisory. Not in the curated list.
- **F9 (`hardcoded-secret`, NOT net-new)** — **blocks anyway**, under Rule 1. This is the finding the exercise's debug task is built around: unlike every SAST and SCA finding in this batch, a secret's `is_net_new` value never even gets checked, because Rule 1 short-circuits before Rule 3's net-new logic is reached at all.
- **F10 (`known-cve`, critical, NO fix available)** — advisory, even at `critical` severity, because `fix_available` is `False` and the policy requires `True` to block. Blocking here would stall the PR on something nobody can currently act on.
- **F11 (`eval-user-input`, critical, net-new)** — blocks under Rule 3: curated, clears severity, net-new.
- **F12 (`jinja-autoescape-off`, medium)** — advisory. Not in the curated list.

## Why this is the whole point of the exercise

Three wrong-but-plausible policies a rushed implementation might apply, and why each is wrong:

- **"Block every finding above medium severity, full stop."** Wrong: this would block F4 (a pre-existing finding this PR never touched) and F10 (a critical CVE with no fix path), neither of which anyone can meaningfully act on before merging *this specific PR*. It would also fail to single out F9 as a deliberate exception, since a flat severity rule doesn't distinguish "secret" from any other category.
- **"F9 is a baseline finding (`is_net_new: false`), so treat it like F4 and let it merge as advisory."** Wrong, and the exact scenario this session's debug task is built around: a secret sitting in git history is exploitable *right now*, independent of when it was committed or whether this PR touched it. Treating F9 like a SAST finding and applying the net-new rule to it would mean a live, leaked AWS key sits unresolved indefinitely, because no future PR is ever guaranteed to touch `archive/old_script.py` again. Secrets are the deliberate exception to the net-new rule for exactly this reason — Session 11.2 goes deep on what "resolved" even means for a secret (rotation, not just deletion).
- **"Block F10 because it's a critical CVE, fix-available or not — critical means critical."** Wrong in a different way: F10 has no available fix. Blocking on it doesn't get anyone closer to resolving it — there's no upgrade to apply yet — it just stalls this PR (and every future PR touching `requirements.txt`) with no path forward. The correct move is to track it as advisory and escalate for a mitigation (a WAF rule, a feature flag, vendor outreach) outside the merge gate, not to block indefinitely on something unfixable.

## Verifying this script and its data

```
python -m py_compile gate_check.py
python gate_check.py findings.json policy.json
python -c "import json; json.load(open('findings.json')); json.load(open('policy.json'))"
```

All three commands were run against this solution with no errors.
