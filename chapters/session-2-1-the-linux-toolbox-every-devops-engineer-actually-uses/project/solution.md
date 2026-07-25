# Reference Solution: The Flaky Sync Agent

> This is a reference response, not "the" answer — reasonable teams could
> choose different specific numbers. What matters is whether your reasoning
> covers the same ground: why plain `Restart=on-failure` doesn't help with
> Problem 1, what you're trading away with a memory limit, and why a
> stopgap mitigation is explicitly labeled as a stopgap, not a fix.

## The completed unit file

```ini
[Unit]
Description=Partner order sync agent
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=syncagent
Group=syncagent
ExecStart=/opt/sync-agent/bin/sync-agent --config /etc/sync-agent/config.yml

Restart=on-failure
RestartSec=10
StartLimitIntervalSec=300
StartLimitBurst=5

MemoryHigh=512M
MemoryMax=768M

RuntimeMaxSec=1800

[Install]
WantedBy=multi-user.target
```

## Reasoning

### 1. Restart policy

`Restart=on-failure` is still the right base choice — an intentional,
clean stop (an admin running `systemctl stop`) should stay stopped, not
bounce back up, which rules out `Restart=always`. `RestartSec=10` gives a
brief buffer before retrying, on the theory that a real crash (as opposed
to the hang in Problem 1) is often caused by a transient condition
(a bad response, a momentary network blip) that a few seconds' wait
plausibly clears.

`StartLimitIntervalSec=300` / `StartLimitBurst=5` (5 restart attempts in
any 5-minute window) is deliberately more generous than the tight
60-second/3-attempt window used in the lesson's `invoice-worker` example.
That's a judgment call specific to this service: `sync-agent` depends on a
third-party API whose own outages are outside anyone's control, and a
short partner-side outage could plausibly cause several genuine
crash-and-restart cycles in a short window that *aren't* a bug in
`sync-agent` itself. A wider window avoids the unit landing in
`failed (Result: start-limit-hit)` — and going silent — during a partner
outage that will resolve on its own, while still eventually giving up and
paging someone if the crash loop truly never stops.

**Why plain `Restart=on-failure` does nothing for Problem 1:** restart
policy only fires when the process actually *exits*. A hung process that's
blocked forever on a socket read is, from systemd's point of view,
indistinguishable from a perfectly healthy one — it's still there, still
`Sleeping`, PID unchanged, `systemctl status` still reports
`active (running)`. No restart directive of any kind triggers on "the
process is alive but not making progress," because systemd has no way to
know that on its own without help from the application (e.g., a
watchdog `sd_notify()` heartbeat, which this service doesn't implement).
That's exactly why Problem 1 needs a separate mitigation (see #3).

### 2. Memory limits

`MemoryHigh=512M` is a **soft** limit — once the cgroup crosses it, the
kernel starts aggressively reclaiming memory and throttling the process
under memory pressure, but does not kill it outright. Setting this below
the hard limit gives normal batch-spike behavior room to slow down and
recover gracefully rather than being killed immediately at the first sign
of elevated usage — most spikes described in the scenario are expected
and temporary, not runaway leaks.

`MemoryMax=768M` is a **hard** ceiling — if the cgroup exceeds it, the
kernel's cgroup-aware OOM killer terminates the process. This is the
direct fix for the original OOM problem described in the scenario:
instead of a limit-less `sync-agent` causing the *system-wide* OOM killer
to pick some unrelated victim process to save the box, `sync-agent` now
has its own bounded footprint, and if it genuinely runs away past 768M,
only `sync-agent` itself gets killed — a contained, predictable failure
instead of collateral damage to an unrelated service.

**What you're trading away:** a `MemoryMax=`-triggered kill is a `SIGKILL`
— there's no graceful shutdown, and whatever batch `sync-agent` was
mid-processing is lost. That's only an acceptable trade if the
application's own batch processing is designed to be safely resumable
(reprocessing a partially-completed batch on the next run doesn't
duplicate or corrupt data downstream) — which is a real assumption worth
confirming with whoever owns `sync-agent`'s application code, not just
assumed. If batches are *not* idempotent/resumable, a hard memory kill
trades an availability problem (one bad service killed by the OOM killer)
for a correctness problem (lost or partially-applied batch data), which
may be the worse trade depending on what's actually in that queue.

### 3. Bounding the unbounded hang

`RuntimeMaxSec=1800` (30 minutes) forces systemd to terminate the service
if it has been running continuously for longer than that, regardless of
whether it's "healthy" by any other measure — combined with
`Restart=on-failure`, being stopped this way triggers a fresh restart. If
a normal sync cycle reliably completes in a few minutes, 30 minutes
continuously running is already a strong, cheap signal that something is
stuck — almost certainly the exact unbounded-hang failure mode from
Problem 1 — and forcing a restart bounds the worst case from "hung
forever, silently, until a human notices" to "hung for at most ~30
extra minutes before self-recovering."

**Why this is a stopgap, not a fix:** `RuntimeMaxSec=` is a blunt
instrument — it kills and restarts the process on a fixed clock,
regardless of whether it's actually hung or just legitimately mid-batch on
a slow but real large-batch run, which risks interrupting genuinely
healthy long-running work if the window is set too aggressively. The
actual fix for Problem 1 is adding a request timeout to the HTTP client in
`sync-agent`'s own code, so a hung partner request fails fast and
predictably instead of blocking forever — which turns Problem 1 into an
ordinary `Restart=on-failure` case instead of needing a time-based
workaround at all. `RuntimeMaxSec=` buys the team time to ship that real
fix without the current unbounded-hang risk sitting there unmitigated in
the meantime; it should be called out explicitly (in code comments, in the
on-call runbook, or both) as a temporary compensating control tied to a
tracked follow-up item, not treated as the permanent solution.
