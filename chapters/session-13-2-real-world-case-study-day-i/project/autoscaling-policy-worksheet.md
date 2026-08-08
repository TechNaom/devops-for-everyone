# Autoscaling Policy Worksheet: corvus-desk

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `autoscaling-policy-solution.md` once you've made a genuine
attempt.

## Part 1 — What's actually the constraint?

1. **corvus-desk's retrieval-and-generation service runs concurrent LLM
   inference requests, the same shape as halcyon-retail's recommendation
   service.** Using this chapter's Sub-topic 3 reasoning, what resource
   is most likely to become the real bottleneck under a traffic spike,
   and why isn't CPU utilization a safe default to scale on here:
   ___FILL_ME___
2. **What metric would you actually configure the HPA to scale on**, and
   what would you need to expose (a custom-metrics adapter, a specific
   endpoint) to make that metric available to Kubernetes: ___FILL_ME___

## Part 2 — Thresholds and alerting

1. **What scale-up threshold would you set** for your chosen metric, and
   how does halcyon-retail's post-fix 80% threshold (versus its
   pre-incident 94%-and-still-climbing near-failure point) inform the
   number you picked: ___FILL_ME___
2. **What alert would you add as a second line of defense**, independent
   of the autoscaler itself, in case the autoscaling policy misbehaves
   or the metric pipeline breaks: ___FILL_ME___

## Part 3 — Pre-warming for known events

1. **Name two realistic corvus-labs events that would be knowable in
   advance** (the same way halcyon-retail's flash sale start time was
   known), where pre-warming corvus-desk's capacity ahead of time would
   make sense: ___FILL_ME___
2. **How far ahead of a known event would you pre-warm**, and what's
   your reasoning for that specific lead time (not just halcyon-retail's
   15 minutes copied without justification): ___FILL_ME___

## Part 4 — Making it reproducible, not a runbook step

1. **Where does this policy actually live** — the HPA manifest, a
   Terraform module, a GitOps-managed config — so that M1's "reproducible
   from a clean state" acceptance bar (Session 13.1) actually holds for
   the autoscaling policy too, not just the base deployment:
   ___FILL_ME___
2. **How would you validate this policy actually works** before it's
   ever tested by a real traffic event, the way halcyon-retail's fix was
   validated by its second flash sale six weeks later: ___FILL_ME___
