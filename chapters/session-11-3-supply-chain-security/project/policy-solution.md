# Policy Solution: Supply Chain Security Policy for `north-star-ai`

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific requirements; what should match is the
*shape* of the reasoning: a code-dependency audit and a model provenance
review are two different disciplines that both belong under "supply chain
security," neither one substitutes for the other, and an unverified,
unpinned, legacy-format model with a lookalike repo circling it is not a
"someday" cleanup item.

## Part 1 — What the SBOM audit already tells you, and what it can't

1. **The two categories call for different responses.** `CATCHABLE_AT_BUILD_TIME`
   matches (the three `urllib3` hits) mean a scanner *should* have caught
   these before they ever shipped — that's not just a vulnerability to
   patch, it's evidence of a process gap (no scanner running in CI, or one
   running against a stale feed) that needs its own investigation alongside
   the patch itself, or the same gap lets the next disclosure through too.
   `ONLY_DISCOVERABLE_VIA_SBOM_NOW` matches (the two `log4j-core` hits)
   aren't a process failure at all — nothing could have caught them earlier
   — but they're not lower priority just because nobody's at fault; a
   CRITICAL RCE is a CRITICAL RCE regardless of why it wasn't caught
   sooner, and both `checkout-api:1.14.2` and `recs-engine:3.2.0` need
   patching now.
2. **`sbom_audit.py`'s whole model is "package name + version, checked
   against a disclosure's affected-version list."** "Unverified uploader,"
   "unpinned mutable reference," and "a lookalike repo appeared last week"
   aren't facts a CVE disclosure record can express — there's no CVE for
   "this specific account might not be who it claims to be" or "this build
   pulls whatever the default branch points to today, which could be a
   different file tomorrow." This isn't a gap in the script's
   implementation; it's a structurally different kind of risk that a
   CVE-matching tool was never designed to see, exactly as Sub-topic 3
   describes.

## Part 2 — Model provenance policy

1. **Minimum requirements before pulling a model from a public hub into a
   build:**
   - Pin to a specific, previously reviewed commit hash or release tag —
     never a mutable branch reference.
   - Prefer a safetensors-format version of the weights when one exists;
     treat a pickle-format-only model as requiring extra scrutiny
     (Hugging Face's automated pickle scanning results, if available,
     should be checked explicitly, not assumed clean).
   - Verify the uploading account is the organization it claims to be —
     a verified-org badge, a known long-established account, or an
     internal team's own account — not just a plausible-looking name.
   - Check for a cryptographic signature over the weights where the
     ecosystem provides one; where it doesn't yet (see point 2 below),
     document that gap explicitly rather than treating "the hash matched
     what the model card said" as equivalent to a real provenance
     guarantee.
2. **`docs-embedder-base` shouldn't be treated identically to `docs-embedder`,
   but it's also not `legacy-summarizer`-level risk.** A verified account,
   safetensors format, and a pinned revision cover three of the four
   concerns directly — the missing signature is a real, remaining gap
   (a file hash published in a model card only proves the file matches
   what that model card claims, not that the model card itself wasn't
   tampered with or that the account publishing it hasn't been
   compromised since). The practical difference: `docs-embedder-base`
   belongs in a "monitor for a signature becoming available, no
   immediate action" tier, not a "block until fixed" tier — the honest
   answer is that the ecosystem's tooling hasn't caught up yet for this
   upstream project, which is a real limitation to document and revisit,
   not something a single team can fully solve on its own this week.
3. **An unpinned reference is a problem even with a perfectly trustworthy
   uploader**, because "the file currently at this location" can change
   for entirely benign reasons — the uploader publishes an update, retrains
   with new data, or renames a branch — and a build that redeploys next
   month will silently pull whatever is there *then*, not what was
   reviewed originally. That's a reproducibility failure independent of
   any attack: two builds run a month apart, with identical code, could
   end up running measurably different model behavior because nobody
   pinned what "the model" actually meant. A pinned commit hash makes the
   build reproducible and makes "what changed" a reviewable diff instead
   of a silent, undocumented substitution.

## Part 3 — This week's actual decision: `legacy-summarizer`

1. **`legacy-summarizer` is an active, urgent risk, not a cleanup item —
   and no single fix among the four gaps would be enough on its own.**
   Pinning the revision alone still leaves a pickle-format file from an
   unverified account in production. Switching only the file format
   doesn't address the unverified uploader or the lookalike repo actively
   trying to confuse anyone searching for this model right now. The four
   gaps compound: an unverified, unpinned reference to a pickle file is
   precisely the shape of the Sub-topic 3 worked scenario (a lookalike
   repo, an old-format checkpoint, no pinned review) — and unlike that
   scenario, this isn't hypothetical; the lookalike repo `north-star-ai`
   is worried about surfaced *last week*, while `legacy-summarizer` is
   *currently running in production*, unpinned, meaning a compromised or
   simply updated upstream file could reach production on the next
   redeploy without anyone reviewing anything.
2. **This week's concrete action:** immediately pin `legacy-summarizer`'s
   current in-production revision by hash (freezing it against any further
   silent changes while triage happens), verify that pinned file's contents
   against any hash the original uploader published historically (to rule
   out it having already been swapped), and open an urgent migration task
   to replace it with a safetensors-format model from a verified source —
   either an internally re-hosted, re-verified copy of the original, or a
   vetted alternative — on a timeline measured in days, not the next
   quarterly cleanup cycle. The service should not be taken down
   pre-emptively (there's no evidence of active compromise, only unverified
   provenance), but it also should not continue redeploying against an
   unpinned reference for one more cycle while the migration is scoped.
3. **`legacy-summarizer` deserves faster action than `CVE-2026-31337`,
   even though the log4j-core CVE is rated CRITICAL and `legacy-summarizer`
   has no CVE at all.** This looks backwards until the actual mechanisms
   are compared: `CVE-2026-31337` is a known, understood vulnerability with
   an available patched version (`log4j-core 2.17.0`, already proven safe
   by `checkout-api:1.15.0` in this same fleet) — the fix is a version bump,
   well-understood and low-risk to apply. `legacy-summarizer`'s risk has no
   CVE precisely because it isn't a known-vulnerable version of anything —
   it's an unverified, unpinned reference that could change to something
   actively malicious at any moment, with a lookalike repo suggesting
   someone may already be trying to make that happen. A CVE with a
   available patch is a solved problem waiting to be applied; an unpinned,
   unverified reference next to an active lookalike is an open, ongoing
   exposure with no patch to apply at all — pinning it is triage, not a
   fix, and the real fix (migrating off it entirely) is the more urgent of
   the two tracks precisely because "no CVE exists yet" describes exactly
   the kind of risk Sub-topic 2 and 3 warn dependency scanning and
   CVE-matching tools cannot see in the first place.
