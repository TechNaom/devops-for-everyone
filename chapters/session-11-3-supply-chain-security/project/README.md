# Project README: Supply Chain Security Policy for `north-star-ai`

## Files

- `scenario.md` — the `north-star-ai` setup: five shipped artifacts and
  three CVE disclosures (code supply chain), plus three models pulled from
  a public hub, one of which is a real, current provenance risk (model
  supply chain). Read this first.
- `fleet_sbom.json` / `cve_disclosures.json` — the fleet's SBOMs and the
  disclosures to audit them against.
- `model_inventory.json` — the three models `north-star-ai` depends on, and
  what's known (or not known) about each one's provenance.
- `sbom_audit.py` — the Core exercise's reference solution, copied here
  unmodified so you can run it directly against this project's own data.
- `policy-worksheet.md` — the file you complete: design a combined
  supply-chain security policy covering both code dependencies and model
  provenance, and decide what `north-star-ai` should actually do about
  `legacy-summarizer` this week.
- `policy-solution.md` — full reasoning and a model policy, once you've
  made a genuine attempt at the worksheet.

## Sample output

```
$ python sbom_audit.py fleet_sbom.json cve_disclosures.json
...
CVE-2026-31337  [CRITICAL]  package: log4j-core
  2 shipped artifact(s) affected:
    - checkout-api:1.14.2 ... -- ONLY_DISCOVERABLE_VIA_SBOM_NOW
    - recs-engine:3.2.0 ... -- ONLY_DISCOVERABLE_VIA_SBOM_NOW

CVE-2026-40221  [MEDIUM]  package: urllib3
  3 shipped artifact(s) affected:
    - recs-engine:3.2.0 ... -- CATCHABLE_AT_BUILD_TIME
    - docs-search:0.9.1 ... -- CATCHABLE_AT_BUILD_TIME
    - docs-assistant:4.1.0 ... -- CATCHABLE_AT_BUILD_TIME

CVE-2026-55010  [LOW]  package: flask
  No shipped artifacts in the fleet are affected.

Summary
-------
  Matches that a build-time scanner could have caught: 3
  Matches only findable now because the SBOM exists:   2
```

The whole point of this project: `sbom_audit.py` handles the code-dependency
side completely — it correctly separates "we should have caught this at
build time" (the urllib3 matches) from "nothing could have caught this
until now" (the log4j-core matches). But it has zero visibility into
`model_inventory.json`'s very different kind of risk: an unverified
uploader, an unpinned mutable reference, a legacy file format with a
code-execution surface, and a lookalike repository that appeared last week.
Designing the policy that covers both, in writing, is the task.

## How to work through it

1. Run `sbom_audit.py` yourself against `fleet_sbom.json` and
   `cve_disclosures.json` and read the output.
2. Read `scenario.md` in full, including `model_inventory.json`'s three
   entries.
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — the combined
   policy design (Part 1), the model provenance requirements (Part 2), and
   this week's actual decision about `legacy-summarizer` (Part 3).
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   table of answers, and the comparison itself is the actual learning
   outcome.

## Verifying the data

```
python -m py_compile sbom_audit.py
python sbom_audit.py fleet_sbom.json cve_disclosures.json
python -c "import json; [json.load(open(f)) for f in ['fleet_sbom.json','cve_disclosures.json','model_inventory.json']]"
```
