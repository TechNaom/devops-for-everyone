# Exercise: SBOM Audit Tool

**Session:** 11.3 — Supply Chain Security
**Format:** Self-paced, stdlib-only Python — no scanner or registry account needed.

## The idea

A dependency scanner answers "is anything known-vulnerable right now" —
it's checked against a vulnerability feed *at the moment the scan runs*.
An SBOM (Software Bill of Materials) answers a different question: "exactly
which components, at which versions, are in this build" — recorded once,
at build time, and kept. The gap between those two questions is the whole
point of this exercise: when a new CVE gets disclosed, a scanner from build
day has nothing more to say, but an SBOM recorded that day is exactly what
lets you find every affected artifact later, without re-scanning source
code from scratch. This exercise has you build the audit tool: given a
fleet of shipped artifacts' SBOMs and a set of CVE disclosures, find every
affected artifact and classify whether the exposure was ever catchable at
build time.

## Files

- `sbom_fleet.json` — four shipped artifacts, each with a `build_date` and
  the exact components (name, version, ecosystem) recorded in its SBOM.
- `cve_disclosures.json` — two CVE disclosures, each with the affected
  package, the exact affected versions, and the date it was disclosed.
- `sbom_audit.py` — the script you'll complete. It loads both files, runs
  the audit logic, and prints a full report. Three `TODO` functions are
  left for you; loading, CLI parsing, and report printing are done.

## Your task

Open `sbom_audit.py` and complete the three `TODO` functions:

1. `find_affected_artifacts(sbom_fleet, disclosure)` — return every
   artifact whose SBOM contains a component matching the disclosure's
   package name and an affected version.
2. `classify_timing(build_date_str, disclosed_date_str)` — return
   `"CATCHABLE_AT_BUILD_TIME"` if the CVE was disclosed on or before the
   artifact's build date, or `"ONLY_DISCOVERABLE_VIA_SBOM_NOW"` if it was
   disclosed after.
3. `build_audit_report(sbom_fleet, disclosures)` — combine the two
   functions above into one report entry per disclosure, including
   disclosures with zero affected artifacts.

Once all three are implemented, running:

```
python sbom_audit.py sbom_fleet.json cve_disclosures.json
```

should print the full audit report and a summary count.

## Sample output (from the reference solution)

```
$ python sbom_audit.py sbom_fleet.json cve_disclosures.json
SBOM Audit Report
==================
Artifacts in fleet: 4
CVE disclosures checked: 2

CVE-2026-31337  [CRITICAL]  package: log4j-core
  Remote code execution via unsafe message-lookup substitution in the logging pipeline -- modeled on the real-world Log4Shell (CVE-2021-44228) disclosure pattern.
  2 shipped artifact(s) affected:
    - checkout-api:1.14.2 (built 2026-02-10T00:00:00Z, version 2.14.1) -- ONLY_DISCOVERABLE_VIA_SBOM_NOW
    - recs-engine:3.2.0 (built 2026-03-20T00:00:00Z, version 2.14.1) -- ONLY_DISCOVERABLE_VIA_SBOM_NOW

CVE-2026-40221  [MEDIUM]  package: urllib3
  Improper certificate validation in redirect handling allows request smuggling under certain proxy configurations.
  2 shipped artifact(s) affected:
    - recs-engine:3.2.0 (built 2026-03-20T00:00:00Z, version 2.0.7) -- CATCHABLE_AT_BUILD_TIME
    - docs-search:0.9.1 (built 2026-06-15T00:00:00Z, version 2.0.7) -- CATCHABLE_AT_BUILD_TIME

Summary
-------
  Matches that a build-time scanner could have caught: 2
  Matches only findable now because the SBOM exists:   2
```

`checkout-api:1.15.0` never appears — it shipped the already-patched
`log4j-core 2.17.0`, so it matches neither disclosure. The two log4j-core
matches are both `ONLY_DISCOVERABLE_VIA_SBOM_NOW` because that CVE wasn't
disclosed until May, months after both artifacts shipped in February and
March. The two urllib3 matches are both `CATCHABLE_AT_BUILD_TIME` because
that CVE was disclosed in January, before either artifact was built in
March and June — a scanner should have caught these before they ever
shipped.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-11/session-11.3/`](../../solutions/week-11/session-11.3/)
— run the reference `sbom_audit.py` against the same files and confirm
your output matches, including the timing classification for every match.

## Verifying it actually runs

```
python -m py_compile sbom_audit.py
python sbom_audit.py sbom_fleet.json cve_disclosures.json
```

The first command should produce no output (syntactically valid). The
second should print a full report ending in a `Summary` section, once your
three `TODO`s are implemented — no stack traces.
