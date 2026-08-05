# Solution: SBOM Audit Tool

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `find_affected_artifacts(sbom_fleet, disclosure)` | A list of `{artifact_id, build_date, matched_version}` for every artifact whose SBOM contains the disclosure's package at an affected version | Loop every artifact, loop every component, keep a match when `component["name"]` equals `disclosure["package_name"]` **and** `component["version"]` is in `disclosure["affected_versions"]`. |
| `classify_timing(build_date_str, disclosed_date_str)` | `"CATCHABLE_AT_BUILD_TIME"` or `"ONLY_DISCOVERABLE_VIA_SBOM_NOW"` | Parse both timestamps and compare them directly: if the CVE was disclosed on or before the build date, a scanner running that day genuinely could have caught it. If disclosed later, no scanner could have — the SBOM recorded at build time is the only reason the exposure is findable today. |
| `build_audit_report(sbom_fleet, disclosures)` | A list of per-disclosure report dicts | For each disclosure, call `find_affected_artifacts`, then call `classify_timing` on each match and attach it as `"timing"`. A disclosure with zero matches still appears in the report with an empty `affected_artifacts` list. |

## Sample output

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

## Why the output comes out the way it does

- **`checkout-api:1.15.0` never appears anywhere.** It shipped
  `log4j-core 2.17.0` — the already-patched version — so it matches
  neither `affected_versions` list. The report is a targeted list of real
  exposure, not a wall of "checked and it's fine" noise for every artifact
  in the fleet.
- **`CVE-2026-31337` (log4j-core) hits two artifacts, both
  `ONLY_DISCOVERABLE_VIA_SBOM_NOW`.** `checkout-api:1.14.2` shipped Feb 10,
  `recs-engine:3.2.0` shipped Mar 20 — the CVE wasn't disclosed until May
  12. No scanner running on either build day could have flagged this; the
  only reason this audit can find these two artifacts three months later
  is that their SBOMs were recorded at build time and kept. This is the
  chapter's central point, made mechanical.
- **`CVE-2026-40221` (urllib3) hits two artifacts, both
  `CATCHABLE_AT_BUILD_TIME`.** This CVE was disclosed January 15 — before
  both `recs-engine:3.2.0` (Mar 20) and `docs-search:0.9.1` (Jun 15) were
  built. A scanner wired into the build pipeline should have caught this
  on day one. If it's showing up in this audit instead, that's a process
  gap — a genuinely different problem from the log4j-core case, and the
  `timing` field is exactly what tells the two apart.

## Verifying this script and its data

```
python -m py_compile sbom_audit.py
python sbom_audit.py sbom_fleet.json cve_disclosures.json
```

Both commands were run against this solution to produce the output above
verbatim.
