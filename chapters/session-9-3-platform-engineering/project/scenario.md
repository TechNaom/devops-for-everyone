# Scenario: Extending the Golden Path to Actually Serve AI Teams

The platform team behind the Core exercise's adoption report has read the
numbers and can't unsee them: `web` (90%) and `data-pipeline` (100%)
adoption look great, `batch-job` (20%) is a usability problem worth
fixing, and `model-serving` (0%) is a hard capability gap — every single
one of six model-serving teams is on a bespoke, hand-rolled setup, exactly
like the lesson's worked scenario, because the golden path genuinely
cannot do what they need yet.

Leadership has approved headcount and roadmap time to close the
model-serving gap. The platform team does **not** have time to build
everything at once, and — this is the actual point of this project — has
learned the hard way from the lesson's worked scenario that shipping an
elegant-looking capability nobody actually adopts is exactly how the
original deployment CLI ended up serving 0% of ML teams for two years
straight. This time, the roadmap has to be sequenced deliberately, and
"done" has to be measured by adoption, not by a shipped feature.

## What's already known

Re-run the Core exercise's analyzer against this project's copy of the
same data to confirm the starting point:

```
python golden_path_adoption.py services.json golden_path_capabilities.json
```

`model-serving` comes back `CAPABILITY_GAP` at 0.0% adoption across 6
services. `batch-job` comes back `ADOPTION_PROBLEM` at 20.0% adoption
across 5 services — a real, separate finding the roadmap also has to
decide whether to address, and if so, when relative to the model-serving
work.

## The capability backlog

The platform team has scoped five candidate capabilities into
[`capability_backlog.json`](capability_backlog.json), each with an
estimated effort in engineer-weeks and a note on what it actually unlocks:

| Capability | Effort (weeks) | Unlocks | Note |
|---|---|---|---|
| `gpu-node-pool-scheduling` | 6 | model-serving | Hard blocker — no model-serving deployment can run at all without it |
| `model-artifact-mounting` | 3 | model-serving | Needed to load a checkpoint into the container at startup — useless without GPU scheduling, and vice versa |
| `warmup-aware-health-check` | 1 | model-serving | Cheap fix — without it, deployments get killed by the default readiness probe before the model finishes loading, even after the two items above ship |
| `batch-job-self-service-onboarding` | 2 | batch-job | Fixes the *adoption problem*, not a capability gap — removes the manual ticket step suppressing an already-working capability |
| `gpu-cost-quota-dashboard` | 4 | model-serving | Not a blocker to start — but ML teams and finance both want cost visibility before committing production workloads to shared GPU infrastructure at scale |

Total backlog: 16 engineer-weeks if everything ships. The team almost
certainly won't get budget or time to build all five before leadership
wants to see a result.

## Core path vs. Pro path in this session

The Core-path takeaway: adoption data alone tells you *that* something is
wrong and roughly *why* (capability gap vs. adoption problem) for the
service types that already exist in the data. The Pro-path judgment: given
that diagnosis, deciding what to build first, in what order, and — the
part teams skip — how you'd actually know six months from now whether the
work paid off, rather than declaring victory the moment a capability ships
and nobody checks whether ML teams actually migrated onto it.
