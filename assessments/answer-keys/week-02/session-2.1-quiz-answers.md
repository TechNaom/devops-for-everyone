# Session 2.1 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

`top`/`htop` refreshes live and sorts by CPU/memory usage by default, which makes it the right first tool when the complaint is vague ("the box is slow") and you need to see *right now* what's consuming resources. `journalctl -u <unit> -f` (A) is the right tool once you already know *which* service you're investigating and want its logs, not a system-wide resource view. `systemctl list-units` (C) shows unit state, not live resource consumption. `apt list --installed` (D) is a package-management query, unrelated to what's currently running or how much it's using.

---

**2. Grading guidance**

A strong answer explains that `Z` (zombie) means the process has already finished executing, but its parent process hasn't yet called `wait()` to collect its exit status — the kernel keeps a small residual record of it (PID, exit code) until that happens. A single zombie briefly appearing is normal and not a problem. A *growing, persistent* pile of zombies means a parent process is failing to reap its children at all — a real, diagnosable bug in that parent's code (or in a script that spawns children and never checks on them) — and while zombies don't consume meaningful CPU or memory themselves, they do consume PID-table slots, and on some systems can eventually contribute to running out of available PIDs. Partial credit if the answer identifies "parent hasn't cleaned up after it" without the precise `wait()` terminology.

---

**3. Answer: C**

Without a start-limit cap, `Restart=on-failure` alone will keep restarting a crashing service indefinitely and immediately (moderated only by `RestartSec=5`'s delay) — a service crash-looping due to a real bug will just keep hammering the host, consuming CPU/IO on each failed startup attempt, potentially masking the real problem by making the unit *look* like it's still "trying." `StartLimitIntervalSec=`/`StartLimitBurst=` caps the number of restart attempts within a time window, and once exceeded, systemd stops trying and marks the unit `failed (Result: start-limit-hit)` — forcing a human to look at it rather than letting it loop forever unnoticed. A is wrong (restart still happens per `Restart=on-failure`, just uncapped). B is wrong (that's an `[Install]`-section issue, unrelated). D is wrong (`User=` is unaffected by restart-limit settings).

---

**4. Grading guidance**

A strong answer identifies that the deploy process almost certainly wrote or rewrote the config file **as root** (a common necessity when writing into `/etc`), and the file ended up with root-only ownership and mode `600` — either because a `cp`/`install` step used default permissions, or because a previous, correctly-permissioned version of the file was overwritten and its group ownership/mode wasn't reapplied. The service itself, correctly, runs as a non-root dedicated account, and that account has no read access to a root-only file, so it fails at startup with `Permission denied`, restarts repeatedly per its `Restart=` policy, and hits `StartLimitBurst`, landing in `failed (Result: start-limit-hit)`.

**Immediate fix:** `chown root:<service-group> <file>` and `chmod 640 <file>` (or whatever ownership/mode restores the service account's read access), then `systemctl reset-failed <unit>` (required because systemd won't restart a unit that's hit its start-limit until the failed state is explicitly cleared) followed by `systemctl start <unit>`.

**Systemic fix:** the deploy/config-rotation step itself should be changed to always set the correct ownership and mode on that file every time it writes it, so the next routine deploy or rotation can't silently regress the same permission dependency again — relying on a human noticing and manually re-applying permissions after each incident is not a durable fix. Partial credit if the answer identifies the permission root cause and immediate fix but doesn't distinguish it from the systemic/process fix.

---

**5. Grading guidance**

- **`[Unit]`:** describes the unit's identity and its relationship to other units — `Description=` for human-readable metadata, and ordering/dependency directives like `After=`/`Before=` (ordering only) and `Wants=`/`Requires=` (soft vs. hard dependency).
- **`[Service]`:** describes how systemd should actually run and supervise the process — `Type=` (how systemd should interpret the main process, e.g. `simple` vs. `forking` vs. `oneshot`), `ExecStart=` (the command to run), `User=`/`Group=` (what account it runs as), and restart behavior (`Restart=`, `RestartSec=`, `StartLimitIntervalSec=`/`StartLimitBurst=`).
- **`[Install]`:** only takes effect when you run `systemctl enable`/`disable` — `WantedBy=multi-user.target` (or similar) tells `enable` which target's dependency tree to symlink this unit into, so it starts automatically at boot.

**No `[Install]` section:** the unit can still be started and stopped manually with `systemctl start`/`stop` just fine, but `systemctl enable` has nothing to link the unit into and will either error or silently produce no effect — meaning the service will *not* come back up automatically on the next reboot, which is a quiet, easy-to-miss bug in a hand-written unit file. Full credit requires all three sections correctly described and the `[Install]`-missing consequence explicitly addressed.

---

**6. Grading guidance**

**Pinning exact versions:** guarantees reproducibility — the exact bits tested in staging are the exact bits running in production, and any two hosts provisioned at different times end up identical. The cost is that pinned software doesn't receive security patches automatically; someone has to actively track CVEs and schedule upgrades, or the pinned version quietly becomes a growing liability.

**Always-latest:** gets security fixes automatically with no manual tracking required, at the cost of reproducibility — two machines provisioned days apart can silently diverge, and an upstream release can break production with no corresponding change on your own side to point to during debugging, which is a genuinely hard failure mode to diagnose.

**The mature middle ground:** pin exact versions anywhere reproducibility actually matters (container base images, IaC-provisioned hosts, anything under change control), but pair that with an active, scheduled process for rolling pinned versions forward — automated dependency-update tooling (e.g., Dependabot/Renovate-style bots) opening a PR to bump the pinned version, which then goes through the normal CI/CD and review process — rather than either freezing a version forever or floating permanently unpinned. Full credit requires both sides of the trade-off and a description of the middle-ground approach, not just "it depends."
