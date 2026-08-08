# Autoscaling Policy Solution — corvus-desk, Worked in Full

## Part 1 — What's actually the constraint?

1. **The likely bottleneck**: corvus-desk's retrieval-and-generation
   service holds KV-cache state for every concurrent generation request,
   exactly like halcyon-retail's recommendation service. Under a support
   ticket surge, concurrent generation requests can push GPU memory
   toward its ceiling well before CPU utilization (or even raw GPU
   compute utilization) looks saturated. CPU is not a safe default here
   for the same reason it wasn't for halcyon-retail: it measures a
   resource that isn't the one actually constraining this specific
   workload shape.
2. **The metric to scale on**: GPU memory utilization (KV-cache occupancy
   relative to capacity), exposed via a custom-metrics adapter reading
   from the inference server's own metrics endpoint (most serving
   frameworks expose this natively), wired into the HPA via the
   Kubernetes custom/external metrics API rather than the built-in
   CPU/memory resource metrics.

## Part 2 — Thresholds and alerting

1. **Scale-up threshold**: 75% GPU memory utilization — slightly more
   conservative than halcyon-retail's post-fix 80%, because corvus-desk
   is a newer deployment with less production history to validate scale-out
   latency against; the number should tighten toward 80% once a few
   real traffic events confirm the scale-out completes with comfortable
   headroom. halcyon-retail's pre-incident near-failure point (94%+ and
   still climbing, unmonitored) is the number to stay far away from, not
   the number to threshold near.
2. **A second line of defense**: a GPU-memory alert at the same 75%
   threshold, routed to whoever is on call for corvus-desk during
   support hours, independent of whether the HPA itself successfully
   scales out — so a metrics-pipeline failure or a misconfigured HPA
   doesn't silently remove the only safety net.

## Part 3 — Pre-warming for known events

1. **Two realistic knowable-in-advance events**: (1) a new
   corvus-labs product launch, which reliably drives a spike in
   "how does X work" tickets in the following 24–48 hours; (2) a
   scheduled maintenance window or planned outage of a corvus-labs
   product itself, which reliably drives a spike in "is this related to
   an outage?" tickets starting almost immediately once customers notice.
2. **Lead time**: 20 minutes ahead of a product launch's announced go-live
   time (slightly more conservative than halcyon-retail's 15, because a
   support-ticket surge following a launch tends to ramp over minutes
   rather than the near-instant spike a flash sale's "doors open" moment
   produces) and pre-warming should begin the moment a maintenance
   window starts, not ahead of it, since a maintenance-driven ticket
   surge follows the outage rather than a scheduled clock time.

## Part 4 — Making it reproducible, not a runbook step

1. **Where the policy lives**: the HPA's metric configuration and
   threshold live in the same manifests repo GitOps already watches for
   corvus-desk's base deployment (Session 13.1's Week 8 mapping), so a
   fresh sync reproduces the autoscaling policy along with everything
   else — not a value someone sets by hand in a cluster and forgets to
   commit. The custom-metrics adapter itself is provisioned via the same
   Terraform module that provisions the cluster, so `terraform apply`
   plus a GitOps sync reproduces the entire autoscaling pipeline, metric
   source included, satisfying M1's reproducibility bar for this layer
   too, not just the base service.
2. **Validating it before a real event**: a load test replaying a
   realistic support-ticket-surge traffic shape (a step increase over 2–3
   minutes, sustained for 20+ minutes) against a staging deployment of
   corvus-desk, confirming the custom metric triggers a scale-out before
   GPU memory crosses the 75% threshold with real headroom remaining —
   the same dry-run discipline that gave halcyon-retail's platform team
   confidence going into its second flash sale, rather than finding out
   for the first time during a real event.
