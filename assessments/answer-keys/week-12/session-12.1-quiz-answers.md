# Session 12.1 Quiz — Answer Key: The Model Lifecycle, End to End

**Q1. Answer: B.**
A gate exists to require a specific, checkable condition before a model can move to the next lifecycle stage — a registry entry and a linked training run to become a candidate, a passing eval gate to become a production champion. This mirrors Session 3.4's CI gates for code, just one stage earlier in the pipeline. A, C, and D describe no actual mechanism — slowing releases, renaming files, and satisfying a checkbox aren't what a gate checks or why it exists.

**Q2. Model answer:**
It cost them the ability to roll back quickly during an incident. Because `eta-predictor` had no registry entry and no linked training run, there was no durable, known-good version to promote back to — "roll back" turned into "reconstruct a candidate from git history and guesswork," which took 6 hours 40 minutes during peak shipping week. It also meant nobody could say with certainty what data the model had been trained on or what its original validation metrics were, which matters beyond incidents too (compliance, bias audits, catching slow drift before it becomes an outage). The core cost: a model with no registry entry has no durable identity, so there's nothing to roll back *to*, only something to rebuild from scratch.

**Q3. Answer: training run.**

**Q4. Model answer:**
No — "still running with no visible errors" is not evidence that Model B still meets the bar it was promoted on. Production status proves a model was *once* validated against a specific dataset and metric; it says nothing about whether the model's input distribution has since drifted, or whether its output quality has silently degraded in ways that don't show up as an outage or an error. That's a category error atlas-freight's own incident illustrates: `eta-predictor` served traffic for 214 days with zero visible problems until a regression suddenly became obvious during peak week — the drift had almost certainly been building the whole time, just not loudly enough to notice without an enforced re-validation check.

**Q5. Answer: C.**
The underlying regression wasn't necessarily easier to diagnose the second time — what changed was that the fix (mandatory registry entry + linked training_run_id for every production promotion) meant a known-good prior version already existed in the registry, so "roll back" became a matter of promoting it rather than reconstructing an artifact from scratch. A, B, and D aren't the actual mechanism the chapter describes — nothing in the story suggests the second bug was inherently simpler, more staffed, or tooled differently at the deployment-mechanics level.

**Q6. Model answer:**
No — a uniform cadence is a reasonable starting default, not a universal law. What should actually drive the cadence per model is business criticality (how much damage a stale, silently drifting version does if left unchecked) and how quickly that specific model's input distribution actually moves in practice — a model consuming seasonal or rapidly shifting data needs tighter re-validation than one consuming something close to stationary. Applying the same 90-day default to a low-traffic internal model and a high-volume customer-facing model like `eta-predictor` doesn't reflect that these two models carry very different risk if they drift out of policy.
