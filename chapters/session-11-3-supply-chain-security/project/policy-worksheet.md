# Policy Worksheet: Supply Chain Security Policy for `north-star-ai`

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — What the SBOM audit already tells you, and what it can't

1. **`sbom_audit.py`'s report separates `CATCHABLE_AT_BUILD_TIME` matches
   from `ONLY_DISCOVERABLE_VIA_SBOM_NOW` matches.** Given this scenario's
   real numbers, what does each category call for as a next step, and
   should they be treated with the same urgency? ___FILL_ME___ (Hint: one
   category represents a process gap someone should investigate — why
   wasn't this caught already? — while the other represents a genuinely new
   piece of information nobody could have had earlier.)
2. **Why is `model_inventory.json`'s risk invisible to `sbom_audit.py` no
   matter how well the script is written?** ___FILL_ME___ (Hint: think
   about what kind of fact a CVE disclosure record actually contains, and
   whether "unverified uploader" or "unpinned mutable reference" could ever
   be expressed as a package name plus an affected-version list.)

## Part 2 — Design a model provenance policy

Using `docs-embedder` (verified account, safetensors, pinned, signed) as
the example of what "done right" looks like, and `legacy-summarizer`
(unverified account, pickle, unpinned, lookalike repo just appeared) as the
counter-example:

1. **What should be required before any model from a public hub is pulled
   into a build, at minimum?** List the specific checks, not a general
   principle: ___FILL_ME___.
2. **Should `docs-embedder-base` (verified account, safetensors, pinned,
   but *no* cryptographic signature available from the upstream org) be
   treated the same as `docs-embedder`, or does the missing signature
   change anything?** Justify your answer: ___FILL_ME___.
3. **What's the specific, practical difference between "pin to a reviewed
   commit hash" and "pull whatever the repository's default branch
   currently points to"** — walk through what could go wrong with the
   unpinned approach even if the uploader's account is never compromised
   and nothing malicious ever happens: ___FILL_ME___.

## Part 3 — This week's actual decision: `legacy-summarizer`

Using the real facts from `scenario.md`: unverified uploader, pickle
format, unpinned reference, and a near-identical lookalike repository that
appeared last week.

1. **Is `legacy-summarizer` an active, urgent risk, or a lower-priority
   cleanup item? Justify your answer using the specific combination of
   facts above** — would removing just one of the four (say, only pinning
   the revision, but leaving the format and verification unaddressed) be
   enough? ___FILL_ME___.
2. **What is the concrete, specific action `north-star-ai` should take this
   week**, given that `legacy-summarizer` is currently running in
   production? ___FILL_ME___.
3. **Contrast this with `CVE-2026-31337` (the log4j-core disclosure) from
   Part 1** — both are real, current risks discovered this week. Which one
   deserves faster action, and why? Use this session's Sub-topic 3
   distinction between a known-CVE risk and a provenance risk with no CVE
   database entry at all to justify your ranking: ___FILL_ME___.
