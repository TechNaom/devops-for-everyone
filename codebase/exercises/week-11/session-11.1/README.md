# Exercise: CI Gate Classifier

**Session:** 11.1 — DevSecOps Fundamentals
**Format:** Self-paced, stdlib-only Python — no real scanner or CI system needed.

## The idea

This chapter's whole point is that shift-left security only works if
something deliberately decides which findings block a merge and which stay
advisory. This exercise builds that decision engine: given `findings.json`
— a real pull request's mixed batch of SAST (Semgrep), SCA (Trivy), and
secret-scanning (Gitleaks) findings — and `policy.json` — a curated
blocking policy — classify every finding as `block` or `advisory` and
report whether the PR as a whole should be blocked.

The subtle part, on purpose: two findings (`F4` and `F9`) both have
`is_net_new: false`, but they get classified completely differently. `F4`
is a SAST finding on pre-existing code and stays advisory — this PR didn't
introduce it. `F9` is a hardcoded secret on pre-existing code and still
blocks — a leaked credential is exploitable the instant it exists,
independent of when it was committed or whether this PR touched it. Get
the rule ordering wrong (checking net-new before checking for the
always-block category) and you'll silently let a real, leaked secret merge
as advisory.

## Files

- `findings.json` — 12 findings across three tools on one pull request:
  `gitleaks` (secrets), `semgrep` (SAST), `trivy` (SCA). Each finding has
  an `id`, `tool`, `category`, `rule_id`, `severity`, `is_net_new`,
  `fix_available`, and `file`.
- `policy.json` — the curated blocking policy: which categories always
  block, which SAST rules are curated as high-confidence, the minimum
  severity to block, and the SCA blocking conditions.
- `gate_check.py` — the script you'll complete. It loads both JSON files,
  classifies every finding, and prints a full report. Three `TODO`
  functions are left for you to fill in; loading, reporting, and the CLI
  entry point are done for you.

## Your task

Open `gate_check.py` and complete the three `TODO` functions:

1. `severity_at_least(severity, min_severity)` — rank comparison using
   `low < medium < high < critical`, not alphabetical string comparison.
2. `classify_finding(finding, policy)` — apply three rules, in order,
   first match wins: always-block categories (secrets) win outright;
   SCA (`trivy`) findings block only on exact severity match plus an
   available fix; everything else blocks only if curated, severity
   clears the bar, and it's net-new.
3. `evaluate_gate(findings, policy)` — classify every finding, sort into
   `blocking`/`advisory` lists, and report `"BLOCKED"` if any blocking
   findings exist, else `"PASS"`.

Once all three are implemented, running:

```
python gate_check.py findings.json policy.json
```

should print every finding sorted into blocking vs. advisory, followed by
a gate verdict.

## Sample output (from the reference solution)

```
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

Notice what this output proves, concretely:

- **`F9` blocks despite `is_net_new: false`** — a hardcoded secret in
  pre-existing code (`archive/old_script.py`) still blocks the merge,
  because Rule 1 (always-block categories) checks the finding's
  `category` before anything else in the policy is even consulted.
- **`F4` stays advisory despite being a curated, high-severity rule** —
  because it's `is_net_new: false`. The curated-rule-set logic only
  applies to net-new code; a pre-existing finding this PR didn't
  introduce doesn't get to block this PR.
- **`F10` stays advisory despite `critical` severity** — because
  `fix_available` is `False`. Blocking on a CVE with no upgrade path
  would stall the PR on something nobody can currently act on.

That's the whole point of this exercise: a policy that just checks
severity, or just checks the curated rule list, or just checks net-new
status, in isolation, gets several of these 12 findings wrong. Only
applying all three rules in the correct order gets every finding right.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-11/session-11.1/`](../../solutions/week-11/session-11.1/)
— run the reference `gate_check.py` against the same `findings.json` and
`policy.json` and confirm your output matches exactly, line for line.

## Verifying it actually runs

```
python -m py_compile gate_check.py
python gate_check.py findings.json policy.json
```

The first command should produce no output (syntactically valid). The
second should print the full blocking/advisory report and gate verdict
above, once your three `TODO`s are implemented — no stack traces.
