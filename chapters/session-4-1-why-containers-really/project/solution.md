# Solution & Reference Reasoning: The Noisy Neighbor on `shared-host-07`

## Filled-in `limits-template.yml`

```yaml
services:

  pricing-service:
    image: pricing-service:latest
    deploy:
      resources:
        limits:
          cpus: "1.0"       # hard ceiling well above its normal ~0.3 cores --
                              # generous headroom for traffic spikes
          memory: "768m"    # ~2.5x its steady ~300MB footprint

  report-generator:
    image: report-generator:latest
    deploy:
      resources:
        limits:
          cpus: "2.0"       # capped well below the host's 8 cores, so even
                              # at full burst it cannot consume every core
                              # pricing-service might need
          memory: "4g"      # generous enough to let the nightly batch job
                              # actually finish, without unbounded growth

  webhook-relay:
    image: webhook-relay:latest
    deploy:
      resources:
        limits:
          cpus: "0.5"
          memory: "512m"    # steady use is low, but retry bursts get real
                              # headroom without being exposed to a
                              # neighbor's leak

  log-shipper:
    image: log-shipper:latest
    deploy:
      resources:
        limits:
          cpus: "0.5"
          memory: "384m"    # tight -- deliberately sized just above its
                              # normal footprint, so its own known leak hits
                              # ITS OWN ceiling well before it can pressure
                              # the rest of the host's 16GB
```

(These exact numbers are illustrative and depend on real measured usage in a
live system — the reasoning below is what actually matters, not matching
these numbers precisely.)

## 1. Why these specific numbers, not just "give it less"

The core design principle: **size each limit against that container's own
observed normal-plus-reasonable-burst behavior, not an even split of the
host's total capacity.** Splitting 8 cores and 16 GB evenly four ways would
under-provision `report-generator` (which genuinely needs a burst to finish
its batch job) while wildly over-provisioning `log-shipper` (which has no
legitimate reason to ever need more than a few hundred MB). `pricing-service`
gets a CPU ceiling well above its steady 0.3-core usage specifically because
a *latency-sensitive* service needs burst headroom for its own traffic
spikes — capping it too tightly would just move the noisy-neighbor problem
onto itself. `log-shipper`'s memory limit is deliberately tight and close to
its actual normal footprint, precisely because its leak is a known, accepted
fact — the limit's job here isn't generosity, it's containment.

## 2. How a CPU limit on `report-generator` changes the `pricing-service` incident

Without any CPU limit, the kernel's default scheduler treats every runnable
process on the host as roughly equally entitled to CPU time — when
`report-generator`'s batch job goes fully CPU-bound at the same moment
`pricing-service` needs to serve a traffic spike, both containers are
competing for the same finite CPU cycles with no guardrail favoring either
one, and `pricing-service`'s requests simply wait longer for CPU time,
which is exactly what a p99 latency spike from 150ms to 4s looks like.

With `report-generator` capped at `cpus: "2.0"` on an 8-core host, the
kernel's cgroup CPU controller enforces a hard ceiling: `report-generator`
can consume up to two full cores' worth of CPU time, but never more, no
matter how CPU-hungry its batch job gets. That guarantees at least 6 cores'
worth of CPU capacity remain available to the rest of the host — including
`pricing-service` — regardless of what `report-generator` is doing at any
given moment. The batch job might take somewhat longer to finish under its
own cap, but `pricing-service`'s access to CPU time is no longer at the
mercy of an unrelated team's nightly job running late.

## 3. How a memory limit on `log-shipper` changes which process the OOM killer targets

Without any memory limits configured, when `log-shipper`'s slow leak
eventually exhausts the host's available memory, the kernel's global
out-of-memory killer has to choose *some* process on the entire host to
kill, using its own badness-score heuristics (roughly: memory usage,
adjustable priority, and a few other signals) — which is exactly how
`webhook-relay`, an entirely unrelated, well-behaved container, got killed
in the incident described, instead of the container that actually caused
the memory pressure.

With `log-shipper` given its own `memory: "384m"` cgroup ceiling, the
kernel enforces that limit *at the cgroup level*, well before host-wide
memory is threatened: once `log-shipper`'s own usage crosses 384 MB, the
kernel's OOM killer acts *within that cgroup specifically*, and the process
killed is `log-shipper`'s own process — not some other, unrelated container
that happens to be running on the same host. `log-shipper` still eventually
gets killed either way (its leak is real and unaddressed at the code level),
but which process pays for that leak changes completely: from "whichever
neighbor the kernel's global heuristics happen to pick" to "the actual
container responsible, and only that container." That's a strictly better
failure mode — the blast radius of a known, accepted bug is now scoped to
the container that has the bug, instead of leaking out onto its neighbors.

## 4. What per-container limits on one host cannot fix

Per-container `cpus`/`memory` limits are a **single-host** mechanism — they
govern how the host's *existing* CPU and memory get divided among the
containers already scheduled onto that host. They say nothing about
**whether `report-generator` should have been scheduled onto this
particular host at all**, given its known bursty resource profile, or
whether `shared-host-07` has enough total spare capacity across all four
containers' worst-case simultaneous demand in the first place. If the sum
of every container's configured limit legitimately exceeds what the host
can provide during a true worst case, cgroup limits contain the *chaos* of
contention but can't manufacture capacity that doesn't exist on that host.
Deciding *which host* a workload should run on, based on its resource
profile, bin-packing multiple workloads efficiently across a fleet of
hosts, and moving workloads when a host becomes oversubscribed, is exactly
the job of a scheduler operating across many hosts — which is precisely
what Kubernetes' scheduler exists to do, starting in Session 5. This
project's limits are the *prerequisite* correct input to that scheduler
(accurate, honest resource requests/limits per container); they are not a
substitute for the scheduling decision itself.
