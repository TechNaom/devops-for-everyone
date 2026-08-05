# Scenario: Supply Chain Security Policy for `north-star-ai`

`north-star-ai` ships five backend artifacts and depends on three ML
models pulled from a public model hub. Security has always meant "run a
dependency scanner in CI" — nobody has ever formally distinguished that
from "keep an SBOM for every build," and nobody has ever written a
provenance policy for the models the company pulls in from outside. Both
gaps just became real, concrete problems in the same week.

## What the Core exercise's tool already tells you

`sbom_audit.py` — the same script from the Core exercise, unmodified — runs
against this project's own fleet and disclosure data:

```
python sbom_audit.py fleet_sbom.json cve_disclosures.json
```

It reports three CVE disclosures against `north-star-ai`'s five shipped
artifacts:

- **`CVE-2026-31337` (log4j-core, CRITICAL)** — affects `checkout-api:1.14.2`
  and `recs-engine:3.2.0`, both built *before* this CVE was disclosed. Both
  are `ONLY_DISCOVERABLE_VIA_SBOM_NOW` — no scanner running on either build
  day could have caught this; the SBOMs recorded at build time are the only
  reason these two artifacts are findable today, months later.
- **`CVE-2026-40221` (urllib3, MEDIUM)** — affects `recs-engine:3.2.0`,
  `docs-search:0.9.1`, and `docs-assistant:4.1.0`, all three built *after*
  this CVE was already disclosed. All three are `CATCHABLE_AT_BUILD_TIME` —
  a scanner running at build time, checking against an up-to-date feed,
  should have caught every one of these before they ever shipped.
- **`CVE-2026-55010` (flask, LOW)** — affects nobody. The fleet's one Flask
  component is on a version outside the affected range. This disclosure
  still appears in the report with an empty affected-artifacts list, which
  is itself useful: it's a documented, checked "no" rather than silence.

That's the whole Core-exercise story, and it already teaches the SBOM-vs-scan
distinction cleanly. But `north-star-ai` also has a second, structurally
different supply chain the script above has no concept of at all.

## The second supply chain: three models pulled from a public hub

`model_inventory.json` lists the three ML models `north-star-ai`'s services
depend on:

- **`docs-embedder`** — an internal fine-tune, published under the company's
  own verified org account, saved in safetensors format, pinned to a
  specific reviewed commit hash in every build. This is what "done right"
  looks like.
- **`docs-embedder-base`** — the open base model `docs-embedder` was
  fine-tuned from, pulled from a well-known, long-established, verified
  organization's account. Safetensors format, pinned revision. No
  cryptographic signature is available from the upstream org yet — only
  file hashes published in the model card.
- **`legacy-summarizer`** — pulled directly by name into the internal-tools
  service about six months ago by an intern who has since left, still
  running in production today. The uploader account is **unverified**. The
  file is in **pickle format** — an old-style `.bin` checkpoint. The build
  that pulls it in uses **no pinned revision** — it fetches whatever the
  repository's default branch currently points to, every time the service
  redeploys. And, as of last week, a near-identical repository name,
  `summari-ai-tools/legacy-summarizer`, appeared on the hub from a
  *different*, also-unverified account, with a model card that reads almost
  identically to the real one's.

## Why this is harder than the Core exercise

The Core exercise's `sbom_audit.py` finds vulnerable *code* dependencies
across a fleet of builds. It has **no concept of model provenance at
all** — it can't tell you whether `legacy-summarizer` is trustworthy, and
it structurally couldn't, because the risk here isn't a known CVE against a
known package version. It's an unverified uploader, an unpinned mutable
reference that could silently start pulling a different file tomorrow, a
legacy file format with a real code-execution attack surface, and — as of
last week — a lookalike repository that makes "which one is the real one"
no longer obvious even to a careful human. Nothing about a dependency
scanner or an SBOM audit, as built in the Core exercise, was ever designed
to catch this. Designing the policy that covers both supply chains
together, and deciding what to actually do about `legacy-summarizer` this
week, is the task.
