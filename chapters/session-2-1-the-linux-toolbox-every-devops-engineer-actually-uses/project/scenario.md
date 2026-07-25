# Project Scenario: The Flaky Sync Agent

`sync-agent` is a small internal daemon: it polls a third-party partner API
every few minutes, pulls down a batch of order records, and writes them into
an internal queue. It's a real service, with two known, unglamorous problems
that nobody has had time to properly fix at the application-code level yet:

**Problem 1 — it occasionally hangs, forever, without crashing.**
The HTTP client `sync-agent` uses to call the partner API has **no request
timeout configured**. Almost all of the time, the partner API responds in
under a second. Rarely — a few times a month — the partner's API hangs on a
request and never responds at all. When that happens, `sync-agent`'s process
doesn't crash or exit; it just sits there, alive, `Sleeping`, waiting on a
socket read that will never return. `systemctl status` shows it as
`active (running)` the entire time, because as far as systemd knows, nothing
has gone wrong — the process hasn't exited, so `Restart=` never has a reason
to fire.

**Problem 2 — it occasionally uses a lot more memory than usual.**
Most of the time, a batch is a few hundred records and memory usage stays
flat. A few times a month, the partner sends an unusually large batch (a
backlog catch-up, or a data export you weren't warned about), and
`sync-agent`'s in-memory processing of that batch spikes memory usage
sharply for a few minutes before returning to normal. Once, this actually
grew large enough that the kernel's OOM killer had to intervene — and
because `sync-agent` was running with no memory limit of its own, the OOM
killer's default scoring picked a different, unrelated process on the same
host to kill instead, taking down a completely unrelated service to save the
box.

Nobody's shipped an app-level timeout fix yet (it's on the backlog, not this
sprint), and the large-batch memory spikes are an expected, if uncomfortable,
part of how the partner's API actually behaves — you can't make either
problem simply disappear from where you sit. Your job is to write a systemd
unit for `sync-agent` that contains the operational damage from both
problems as well as a unit file reasonably can, given that neither underlying
cause is going to be fixed today.

## What you're given

- `ExecStart=/opt/sync-agent/bin/sync-agent --config /etc/sync-agent/config.yml`
- The binary should run as a dedicated account, `syncagent` (already created
  on the host, same as the lesson's `invoicesvc` pattern).
- The service should come back up automatically on boot.

## What you need to design and justify

1. **A restart policy** — `Restart=`, `RestartSec=`, and a start-limit
   (`StartLimitIntervalSec=`/`StartLimitBurst=`) — and an explicit answer to
   *why* plain `Restart=on-failure` alone does nothing for Problem 1.
2. **A memory limit** (`MemoryMax=` and/or `MemoryHigh=`) sized and justified
   against the batch-spike behavior described above, and an explicit
   statement of what you're trading away by setting one (a hard `MemoryMax=`
   kill mid-batch means in-flight work is lost — is that acceptable here, and
   what would make it acceptable or not?).
3. **A mitigation for Problem 1 specifically** — restart policy alone can't
   detect "alive but hung." Name the systemd directive that can bound the
   damage of an unbounded hang even without an app-level timeout, and be
   explicit that this is a stopgap, not a substitute for the real fix.

See `unit-template.service` for the starting point (only `ExecStart=`,
`User=`, and `[Install]` are filled in — everything else is your job), and
`solution.md` for the reference reasoning once you've made a genuine
attempt.
