# Scenario: The Noisy Neighbor on `shared-host-07`

`shared-host-07` is a single physical (or large virtual) machine with 8 CPU
cores and 16 GB of RAM. It runs four unrelated containers side by side,
owned by three different teams, none of whom coordinate with each other on
deploy schedules:

| Container         | Owning team      | Normal behavior                                                              |
|--------------------|-------------------|-------------------------------------------------------------------------------|
| `pricing-service`  | Pricing team      | Steady, low CPU (~0.3 cores), ~300 MB RAM, latency-sensitive (p99 < 150 ms)   |
| `report-generator` | Analytics team    | Bursty: idle most of the day, then a nightly batch job that briefly wants as much CPU and RAM as it can get |
| `webhook-relay`     | Integrations team | Low, steady CPU and RAM, but occasionally receives a burst of retries from a flaky downstream partner |
| `log-shipper`       | Platform team     | Constant, low CPU, but memory usage creeps upward slowly if it isn't restarted periodically (a known, accepted minor leak) |

None of these four containers currently have any `--memory`, `--memory-swap`,
or `--cpus` limit configured — they were all launched with plain
`docker run <image>`, on the assumption that "the host has plenty of
capacity" was enough. It mostly was, until it wasn't.

## What went wrong, once

One night, `report-generator`'s nightly batch job ran roughly 40 minutes
later than usual (an upstream data source was delayed), which pushed it
directly into a spike of real user traffic that `pricing-service` was
handling. `report-generator`'s batch job did what it always does: consumed
as much CPU as the kernel's default scheduler would give it, and grew its
memory footprint several times past its normal footprint while processing
the day's numbers.

With no CPU shares or quota configured on any container, the kernel's
default scheduler divided CPU time across *all* runnable processes on the
host roughly evenly by default — which meant `pricing-service`, a
latency-sensitive service with no CPU guarantee of its own, was starved of
CPU time by `report-generator`'s CPU-hungry batch job running at the same
time. `pricing-service`'s p99 latency spiked from 150 ms to over 4 seconds
for the better part of an hour. No code in `pricing-service` changed. No
deploy happened to `pricing-service` that night. The only thing that changed
was which *other* processes happened to be runnable on the same shared
kernel at the same moment — a pure resource-contention incident, not a bug
in any one service.

Separately, and unrelated to that specific incident, `log-shipper`'s known
slow memory creep has, on past occasions, grown large enough to trigger the
kernel's out-of-memory killer — and because none of the four containers had
memory limits set, the OOM killer was free to pick *any* process on the
host to kill based on its own heuristics, and on at least one occasion it
killed `webhook-relay` instead of `log-shipper`, even though `log-shipper`
was the actual source of the memory pressure.

## Your task

Using this session's namespaces/cgroups model, design a set of **per-container
resource limits** for all four containers on `shared-host-07` that would have
prevented (or at least sharply contained) both incidents above, and write up
your reasoning. You are not being asked to fix any application code — every
one of these four behaviors (a nightly batch spike, a slow memory leak, a
retry burst) is treated as a known, accepted fact about the application you
cannot change today. Your job is purely the resource-isolation design, using
only what cgroups (via Docker's `--cpus`, `--cpu-shares`, `--memory`,
`--memory-swap` flags, or their Compose/Kubernetes equivalents) can enforce.

Fill in `limits-template.yml`'s `TODO` sections, then write a short
explanation (a paragraph or two per container is plenty) covering:

1. What CPU and/or memory limit you'd set for each of the four containers, and why that specific number (not just "give it less").
2. Specifically how a CPU limit on `report-generator` would have changed the
   `pricing-service` latency-spike incident — trace the mechanism, not just
   the outcome.
3. Specifically how a memory limit on `log-shipper` changes *which* process
   the OOM killer targets when memory runs out, and why that's a strictly
   better failure mode than the status quo, even though `log-shipper` still
   eventually gets killed either way.
4. One thing a per-container resource limit **cannot** fix about this
   scenario — name the specific gap current cgroup-based, single-host
   resource limits leave open (multi-host scheduling — deciding *which host*
   a container should run on based on its resource needs — is a Kubernetes
   Session 5 topic, not something a `docker run` flag on one host can solve).

Compare your write-up against [`solution.md`](solution.md) once you've made a
genuine attempt.
