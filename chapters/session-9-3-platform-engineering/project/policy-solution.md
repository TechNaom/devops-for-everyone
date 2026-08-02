# Roadmap Solution: Extending the Golden Path for AI Teams

This is a reference — full reasoning, not just an ordered list. Real teams
could reasonably reorder items 2 and 3 below; what should match is the
*shape* of the reasoning: dependency structure determines what's usable,
not just what's built, and "it shipped" is not the same claim as "it
worked," which has to be measured against adoption, not deployment.

## Part 1 — Sequenced backlog

| Order | Capability | Why here, not earlier or later |
|---|---|---|
| 1 | `gpu-node-pool-scheduling` (6 wk) | The hard blocker. Nothing else in the backlog produces anything usable without it — building artifact mounting or a health check first would be shipping features for a workload that still structurally cannot run. Highest effort, but it has to go first because everything else is jointly dependent on it. |
| 2 | `model-artifact-mounting` (3 wk) | The second half of "a model can run at all." Once GPU scheduling exists, this is what turns "a pod can get a GPU" into "a pod can actually load and serve a model." Still not adoptable on its own, but it's the next unblocking step, not a nice-to-have. |
| 3 | `warmup-aware-health-check` (1 wk) | Cheap, and easy to underrate precisely because it's cheap — but without it, every deployment that clears items 1 and 2 gets killed by the default readiness probe before the model finishes loading. Shipping items 1–2 without this would produce a platform that looks done and still doesn't work for a single real deployment. This is the item most likely to get silently skipped in favor of "bigger" work, and skipping it would undo the value of the other two. |
| 4 | `batch-job-self-service-onboarding` (2 wk) | Cheap, high-confidence win, and — critically — it's *independent* of the model-serving dependency chain, so it doesn't compete with items 1–3 for sequencing logic. It can realistically run in parallel with the GPU-scheduling work rather than waiting behind it (see Part 2). Placed fourth here only to reflect that it's a different initiative, not because it's lower priority in an absolute sense. |
| 5 | `gpu-cost-quota-dashboard` (4 wk) | Genuinely useful, but not a blocker for a single team to start deploying — it matters for *sustained*, at-scale adoption and finance's comfort with shared GPU spend, not initial onboarding. Building it before items 1–3 ship would be optimizing for a problem (cost visibility at scale) the platform doesn't have yet, because nothing is running on shared GPU infrastructure through the platform at all. |

## Part 2 — Where `batch-job-self-service-onboarding` fits

1. **It belongs in the same roadmap, but not the same critical path.**
   `batch-job`'s fix is an adoption problem — the capability already
   exists — so it isn't blocked by, and doesn't block, the model-serving
   capability-gap work at all. Treating it as "the same roadmap" doesn't
   mean the same sequence; it means both are legitimate platform-team
   priorities being tracked together, with independent timelines.
2. **A capability gap and an adoption problem should generally run in
   parallel, not compete for the same slot**, precisely because they're
   different kinds of work requiring different skills and different
   people's time: closing a capability gap is an engineering-build
   problem (GPU scheduling, artifact mounting); fixing an adoption
   problem is closer to a process and UX problem (removing a manual
   ticket step). A platform team that only ever works one queue, in
   strict priority order, leaves cheap, high-confidence wins like
   `batch-job` sitting unaddressed for months for no structural reason —
   which is its own kind of failure the Core exercise's classification
   was specifically designed to prevent by naming it a *different*
   problem in the first place.

## Part 3 — Metrics that would have caught the lesson's mistake

1. **The single most important number: the percentage of model-serving
   *teams* (not services, not deployments) that have migrated their
   production model-serving workload off their bespoke setup and onto the
   platform, measured monthly, with a specific check-in date (e.g. 90
   days after `warmup-aware-health-check` ships).** Not "does the
   capability exist" — whether the six ML teams identified in the Core
   exercise's data have actually moved. A dashboard that tracks "78% of
   services on the golden path" without breaking that number out by
   service type and by whether the previously-zero category moved at all
   is exactly the metric that hid the lesson's failure for two years.
2. **Two explanations for a 15% adoption number, and how to tell them
   apart:**
   - **A second-order capability gap**: the shipped capabilities cover
     the common case but miss something a subset of ML teams still need
     (a specific GPU type, a different artifact format, a serving
     framework the mounting logic doesn't support) — check by directly
     asking the teams who haven't migrated *why*, the same way the
     original scenario's ML team gave a specific, concrete reason for
     staying off the platform.
   - **An adoption problem layered on top of a now-closed capability
     gap**: the capability genuinely works, but migration friction (a
     manual cutover process, fear of an unproven feature, lack of
     migration tooling or documentation) is what's actually slow — check
     by looking at whether teams who *have* tried it report it working,
     versus teams who haven't tried it at all citing the old capability
     gap as their reason (which would now be an outdated, but still
     operative, belief).
   The distinction matters because the fix is different in each case,
   exactly like the Core exercise's `capability_gap` vs.
   `adoption_problem` split — treating a lingering adoption problem as
   "we already fixed this, they just haven't noticed" wastes another
   cycle the same way ignoring the original gap did.
3. **A vanity metric this initiative could easily produce:** "all five
   backlog items shipped on schedule." Every item can ship exactly as
   scoped and the platform could still have zero real ML-team adoption if
   nobody actually migrates — the lesson's entire worked scenario is a
   platform team that shipped something well-built and still ended up
   with 0% adoption from the audience that mattered. Shipping is an input
   metric; migrated-team adoption is the outcome metric, and only the
   second one is what "it worked" should be judged against.

## Part 4 — The hard trade-off

Shipping `model-artifact-mounting` and `warmup-aware-health-check` before
`gpu-node-pool-scheduling` finishes would produce two capabilities that
are individually complete and collectively useless — no model-serving
team can deploy anything through the platform without a GPU to schedule
onto, so "progress" measured by items shipped would diverge completely
from progress measured by anything an ML team could actually do
differently. That's precisely the trap the lesson warns about: an
elegant-looking capability nobody can use yet is not meaningfully
different from an elegant-looking capability nobody wants to use — both
produce a dashboard number that looks like progress and isn't. The honest
way to "show progress" while `gpu-node-pool-scheduling` is still in
flight is to report progress on the actual blocker directly (percent
complete, remaining risk, revised date) rather than substituting a
different, easier metric that implies unblocked capability exists when it
doesn't — and, if there's real pressure for a visible interim win, pull
`batch-job-self-service-onboarding` forward instead, since it's genuinely
shippable and adoptable on its own, independent of the GPU-scheduling
critical path.
