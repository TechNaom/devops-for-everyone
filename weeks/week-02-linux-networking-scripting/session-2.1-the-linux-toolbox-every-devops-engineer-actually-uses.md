# Session 2.1: The Linux Toolbox Every DevOps Engineer Actually Uses

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Week 1 was about the culture and structure of DevOps — the Three Ways, the delivery lifecycle, how a team writes and reviews code together. None of that matters at 2 a.m. if you can't answer a much more basic question: *why is this Linux box not doing what it's supposed to do?* Nearly every production system you'll touch in this program — a Kubernetes node, a CI runner, a GPU training host, a container base image — is, underneath everything else, a Linux machine running processes, supervised by an init system, governed by a permission model, with its software installed by a package manager. Kubernetes doesn't replace this layer; it's built on top of it, and it leaks through constantly (a pod that won't start because of a permissions error, a `CrashLoopBackOff` that's really a systemd-style restart loop one layer down).

This chapter covers the four things you'll reach for constantly, in this order, because it's the order you actually debug in: is something running (**processes**), is it supervised properly (**systemd**), can it read what it needs to read (**file permissions**), and did the right version of it actually get installed (**package management**). Get comfortable with all four and you can walk up to almost any Linux box you've never seen before and figure out what's wrong with it in minutes instead of hours.

---

## Part 1: Processes

### What a process actually is

A **process** is a running instance of a program — code loaded into memory, with its own address space, its own set of open file descriptors, and its own execution state. The kernel identifies every process by a **PID** (process ID), a small positive integer assigned when the process is created and never reused while the process is alive. Every process except one has a **parent** — the process that created it — identified by its **PPID** (parent process ID). When your shell runs `ls`, your shell's process **forks** (clones itself), and the child process then **execs** (replaces its own memory image with the `ls` binary). That fork-then-exec pattern is how essentially every process on a Linux system comes into existence: nothing spontaneously starts, everything is spawned by something else that already existed.

The one process with no parent is **PID 1** — the very first process the kernel starts at boot, from which every other process on the system is, directly or transitively, descended. On a modern Linux distribution, PID 1 is **systemd** (Part 2 covers exactly what that means). If a process's parent exits before the child does, the child becomes an **orphan** and gets **reparented** — historically straight to PID 1, though modern systemd can delegate this to a subreaper process instead; either way, something is always responsible for eventually cleaning up after every process.

### The process lifecycle, and why "zombie" is a real technical term

A process moves through a small number of states: **Running** (actively executing or waiting for its turn on a CPU), **Sleeping** (blocked, waiting on I/O or a resource — most processes spend most of their life here), **Stopped** (paused, usually by a signal like `SIGSTOP`), and **Zombie** (`Z` state — the process has finished executing, but its parent hasn't yet called `wait()` to collect its exit status, so the kernel keeps a small record of it around). A zombie isn't a bug by itself — it's a normal, brief transitional state — but a *pile* of zombies means a parent process is failing to reap its children, which is a real, diagnosable bug (and one you'll see called out in `ps` output as `<defunct>`).

### Inspecting running processes: `ps`, `top`, and `htop`

`ps aux` (BSD-style syntax) or `ps -ef` (POSIX-style) gives you a snapshot of every running process. The columns you'll actually read in an incident: `PID`, `PPID` (if you ask for it with `-o`), `USER` (who the process runs as — critical for the permissions story in Part 3), `%CPU` and `%MEM`, `STAT` (process state, including that `Z`), and `COMMAND` (the full command line, which tells you exactly how the process was invoked — often the fastest way to spot that a service was started with the wrong flag or the wrong config path).

```
$ ps -eo pid,ppid,user,stat,%cpu,%mem,cmd --sort=-%cpu | head -5
    PID    PPID USER     STAT  %CPU %MEM CMD
   4821       1 invoicesvc S     12.3  2.1 /opt/invoice-worker/bin/invoice-worker --config /etc/invoice-worker/config.yml
   1        0 root     Ss    0.0  0.1 /sbin/init
    892       1 root     Ssl   0.4  0.3 /usr/lib/systemd/systemd-journald
```

`top` and its friendlier cousin `htop` give you the same information, refreshed live, sorted by resource usage by default — the first tool you reach for when someone says "the box is slow" and you need to know *why*, right now, interactively. `htop`'s tree view (`t`) is genuinely useful here: it lets you see parent/child relationships visually, which is exactly how you notice that a "hung" service has actually forked forty stuck child processes instead of one.

Why this matters for debugging a service that "isn't working": most "it's not working" reports collapse into one of three concrete questions once you look at processes — **is the process running at all** (not in `ps` output — it crashed or never started), **is it running but stuck** (it's there, `STAT` shows it's sleeping on something it should have finished with already, or `%CPU` is pegged at 100% doing nothing useful), or **is it running as the wrong thing** (right PID, but the `USER` column or the `CMD` column shows it's not actually the configuration you think it is). All three are things `ps` and `top` answer in seconds, before you touch a single log file.

---

## Part 2: systemd

### What an init system actually does

An **init system** is the first userspace program the kernel hands control to at boot (PID 1), and it never exits for the life of the machine. Its two jobs: bring the rest of userspace up in the right order, and supervise long-running processes for as long as the system is up — noticing when they die and deciding what to do about it. Modern Linux distributions (Ubuntu, Debian, RHEL/CentOS, Fedora, Amazon Linux 2+) use **systemd**, which replaced the older SysV-style init scripts specifically because it does supervision, parallelism, and dependency management in ways plain shell scripts never handled well.

### Anatomy of a real unit file

systemd manages services through **unit files** — plain-text configuration, usually under `/etc/systemd/system/` for locally managed services. Here's a realistic one for a small internal worker service:

```ini
# /etc/systemd/system/invoice-worker.service
[Unit]
Description=Invoice processing worker
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=invoicesvc
Group=invoicesvc
ExecStart=/opt/invoice-worker/bin/invoice-worker --config /etc/invoice-worker/config.yml
Restart=on-failure
RestartSec=5
StartLimitIntervalSec=60
StartLimitBurst=3

[Install]
WantedBy=multi-user.target
```

**`[Unit]`** describes what the unit *is* and how it relates to other units — `Description` is human-readable metadata, and `After=`/`Wants=` express ordering and soft dependencies (start after the network is up, and try to bring the network up too, but don't hard-fail if it isn't — `Requires=` would be the hard-fail version).

**`[Service]`** is the operational core. `Type=simple` tells systemd the process in `ExecStart` *is* the main process and stays in the foreground (as opposed to `Type=forking`, for older daemons that fork and exit immediately, leaving a child behind, or `Type=oneshot`, for a command that's meant to run once and finish). `User=`/`Group=` say which account the process runs as — a dedicated `invoicesvc` account here, not root (Part 3 explains why that matters). `ExecStart=` is the actual command systemd runs. `Restart=on-failure` tells systemd to restart the service automatically if it exits with a non-zero code (other values: `always`, `on-abnormal`, `no`). `RestartSec=5` waits 5 seconds between restart attempts. `StartLimitIntervalSec=60` / `StartLimitBurst=3` cap it at 3 restart attempts inside any 60-second window — without that limit, a service stuck in a fast crash loop would hammer the box restarting itself dozens of times a second; once the burst limit is hit, systemd gives up and marks the unit **failed** until someone intervenes.

**`[Install]`** only matters for `systemctl enable`/`disable` — it doesn't affect a unit you start manually. `WantedBy=multi-user.target` means "when the system reaches normal multi-user boot state, start this unit" — `enable` creates a symlink that wires the unit into that target; without an `[Install]` section, `systemctl enable` has nothing to link and silently does nothing useful, which is a common, quiet bug in hand-written unit files.

### The commands you'll run daily

```
systemctl start invoice-worker      # start it now
systemctl stop invoice-worker       # stop it now
systemctl restart invoice-worker    # stop, then start
systemctl status invoice-worker     # is it running? recent log lines, PID, memory
systemctl enable invoice-worker     # start automatically on future boots
systemctl daemon-reload             # re-read unit files after you edit one
journalctl -u invoice-worker -f     # follow this unit's logs live
journalctl -u invoice-worker --since "10 min ago"
```

`systemctl status` is almost always your first move when something's wrong — it shows the unit's current state (`active (running)`, `activating (auto-restart)`, `failed`), its main PID, memory usage, and the last handful of log lines inline, which is often enough to tell you where to look next. `journalctl -u <unit>` is where you go for the full story: systemd's structured logging (`journald`) captures everything a service writes to stdout/stderr plus systemd's own lifecycle messages (start, stop, restart, exit code) in one searchable, timestamped stream, filterable by unit, by time window, or by priority (`journalctl -p err`).

---

## Part 3: File Permissions

### The actual permission model

Every file and directory on a Linux filesystem has an **owner** (a user) and a **group**, and three permission classes apply to each: what the **owner** can do, what members of the **group** can do, and what **other** (everyone else) can do. Within each class, three bits: **read** (`r`), **write** (`w`), and **execute** (`x`). `ls -l` shows this as a 10-character string: the first character is the file type (`-` for a regular file, `d` for a directory), then three groups of `rwx` for owner, group, and other.

```
$ ls -l /etc/invoice-worker/tls/server.key
-rw------- 1 root root 1704 Jul 20 09:14 /etc/invoice-worker/tls/server.key
```

That's owner `root` with read+write, group `root` with nothing, other with nothing — mode `600`. **Octal notation** is the compact way this gets written and configured: each `rwx` triplet maps to a digit 0–7 (`r`=4, `w`=2, `x`=1, summed), so `rw-------` is `600`, `rwxr-xr-x` is `755`, and `rw-r-----` is `640`. `chmod 640 file` and `chmod u+rw,g+r,o-rwx file` do the same thing; `chown user:group file` changes ownership; `chgrp group file` changes just the group.

### Why this matters specifically for service accounts

The permission model is also the security model for anything running as a daemon. A service running **as root** can read, write, and execute anything on the box — which means any vulnerability in that service (a bug in a parsing library, an unpatched dependency, a maliciously crafted input) is a vulnerability in *everything the box can do*, not just the service itself. The standard mitigation, and the one used in the unit file above, is a **dedicated, least-privilege system account** — created specifically for one service, with no login shell and no home directory:

```
useradd --system --no-create-home --shell /usr/sbin/nologin invoicesvc
```

That account should own (or have group access to) exactly the files the service needs and nothing more. A config file or TLS private key the service needs to read gets `chown root:invoicesvc` and `chmod 640` (owner root can still manage it, the service's group can read it, nobody else can) rather than being world-readable, and definitely rather than "just run the service as root so nothing has to think about permissions" — the shortcut that turns a contained bug into a full host compromise.

### A realistic misconfiguration, and the production problem it causes

Here's the failure mode this actually produces: a deploy pipeline pushes a new TLS certificate and private key to `/etc/invoice-worker/tls/server.key` as part of a routine rotation, running the copy step **as root** (because the deploy user needs root to write into `/etc`). The default result of a root-run `cp` is a file owned `root:root` with mode `600` — readable only by root. The service itself, correctly, runs as the unprivileged `invoicesvc` account. The moment the service tries to open that key file, it gets `EACCES` (permission denied) from the kernel — not because anything about the service's code changed, but because a routine, "successful" deploy step silently broke a permission dependency nobody was tracking. This is one of the single most common real-world causes of "it was working yesterday and I didn't touch the service, but it's down today" — and it's exactly the kind of gap that only shows up when you check `ls -l` against `whoami`/`id` for the account the service actually runs as, not by staring at application code.

---

## Part 4: Package Management

### What a package manager actually solves

Installing software by hand — download a tarball, compile it, copy binaries into place — doesn't track what else that software depends on, doesn't know what version is installed, and gives you no clean way to remove it later without missing files. A **package manager** solves three problems at once: **dependency resolution** (installing package X automatically pulls in the exact versions of libraries X needs, and refuses the install if those can't be satisfied without breaking something else already on the system), **versioning** (the system always knows precisely what's installed, so you can query it, downgrade it, or reproduce it elsewhere), and **reproducible installs** (the same package name and version installs the same bits on any machine, instead of "whatever the tarball I downloaded happened to contain that day").

On Debian-family systems (Ubuntu, Debian), the underlying tool is `dpkg` and the user-facing tool is `apt`:

```
apt update                     # refresh the local index of available packages
apt install nginx=1.24.0-2     # install a specific pinned version
apt list --installed | grep nginx
apt-mark hold nginx            # prevent this package from being auto-upgraded
```

On RHEL-family systems (RHEL, CentOS, Fedora, Amazon Linux), the equivalent is `rpm` underneath and `yum` (or its modern replacement, `dnf`) on top:

```
yum install nginx-1.24.0
yum list installed | grep nginx
yum versionlock nginx          # the RHEL-family equivalent of apt-mark hold
```

### The architect-level question: pin, or always take latest?

**Pinning** a version means production always installs exactly the version you tested — reproducible, predictable, and immune to a surprise upstream release breaking something on a Tuesday you didn't ask for. The cost is that pinned software doesn't get security patches automatically — someone has to actively track CVEs and schedule the upgrade. **Always-latest** gets you security fixes without anyone lifting a finger, at the cost of reproducibility: two machines provisioned a week apart can end up running different versions of the same package, and an upstream change can break your service in production with zero code change on your side to point at — the exact non-deterministic failure mode this chapter is trying to teach you to recognize quickly.

The real-world answer almost every mature organization lands on is neither extreme: pin exact versions in anything that needs reproducibility (container base images, IaC-provisioned hosts, anything under change control), but pair that with an active, scheduled process for reviewing and rolling forward pinned versions — automated dependency-update tooling opening a pull request for a new pinned version, tested through the normal CI/CD pipeline, rather than either freezing forever or floating unpinned. Pinning without a renewal process just becomes slow-motion technical debt and an unpatched CVE inventory; always-latest without pinning just becomes an unreproducible system nobody can safely rebuild.

---

## A Worked Scenario: The Deploy That "Worked" and Then Didn't

A team ships a routine release of the `invoice-worker` service described above. The deploy pipeline does three things: installs the new package version, rotates the TLS certificate the service uses to talk to a downstream payment gateway, and runs `systemctl restart invoice-worker`. The pipeline reports success. Ninety seconds later, an alert fires: `invoice-worker` is down.

**Step 1 — is it running at all?**

```
$ systemctl status invoice-worker
● invoice-worker.service - Invoice processing worker
     Loaded: loaded (/etc/systemd/system/invoice-worker.service; enabled)
     Active: failed (Result: start-limit-hit) since Mon 2026-07-20 09:15:41 UTC
    Process: 5510 ExecStart=/opt/invoice-worker/bin/invoice-worker --config /etc/invoice-worker/config.yml (code=exited, status=1/FAILURE)
   Main PID: 5510 (code=exited, status=1/FAILURE)
```

`Active: failed (Result: start-limit-hit)` is the first real clue: this isn't a one-time crash, it's systemd's `StartLimitBurst` kicking in — the service tried to start, failed, and systemd's `Restart=on-failure` restarted it, repeatedly, fast enough to hit the 60-second/3-attempt cap from Part 2's unit file, and then gave up. That already tells the engineer this is a *startup-time* failure, not something that broke after running fine for a while — which rules out a whole category of "it ran out of some resource over time" theories before a single log line is read.

**Step 2 — what does the process actually say when it dies?**

```
$ journalctl -u invoice-worker --since "5 min ago"
Jul 20 09:15:38 invoice-worker[5502]: FATAL: cannot open TLS key /etc/invoice-worker/tls/server.key: Permission denied
Jul 20 09:15:38 systemd[1]: invoice-worker.service: Main process exited, code=exited, status=1/FAILURE
Jul 20 09:15:41 systemd[1]: invoice-worker.service: Failed with result 'start-limit-hit'.
```

There it is, in plain text: `Permission denied` on the TLS key. Not a code bug, not a missing binary — a permissions problem, and specifically the exact one Part 3 described.

**Step 3 — confirm it with the permission model directly, don't guess.**

```
$ ls -l /etc/invoice-worker/tls/server.key
-rw------- 1 root root 1704 Jul 20 09:15 /etc/invoice-worker/tls/server.key
$ grep '^User=' /etc/systemd/system/invoice-worker.service
User=invoicesvc
```

Mode `600`, owner `root:root` — readable only by root. The unit file, correctly and deliberately, runs the service as `invoicesvc`, a dedicated least-privilege account. The pipeline's certificate-rotation step ran as root (it has to, to write into `/etc`), and its `cp`/`install` left the new key with root-only permissions — overwriting whatever correct group ownership the *previous* key file had. Nobody edited the unit file, nobody touched the application code, and the package upgrade itself installed cleanly; the actual root cause is a single automated step in the deploy pipeline that silently reset a permission dependency it didn't know it owned.

**Step 4 — fix it, then fix the actual gap.**

The immediate fix is one command: `chown root:invoicesvc /etc/invoice-worker/tls/server.key && chmod 640 /etc/invoice-worker/tls/server.key`, followed by `systemctl reset-failed invoice-worker && systemctl start invoice-worker` (the `reset-failed` step matters — systemd will refuse to start a unit that hit its start-limit until that failed state is explicitly cleared). The *systemic* fix — the one Session 1.1's Third Way would insist on — is making the certificate-rotation step in the pipeline itself set `root:invoicesvc` ownership and `640` permissions every time it writes the file, so the next rotation can't silently regress this again, rather than relying on a human noticing and re-applying it by hand after the next incident.

Notice how the four topics in this chapter chained together in a completely realistic order: **systemd's** status and restart-limit behavior told the engineer this was a startup failure and where to look; **journalctl** gave the exact error text; **file permissions** (owner, group, octal mode) explained precisely why that error occurred; and the **package/deploy pipeline** was the actual origin of the regression, even though nothing about the package's *dependencies* was at fault. This is what "know your Linux toolbox" actually buys you in production: not trivia, but a fast, deterministic path from "it's down" to "here's exactly why, and here's the one-line fix" in under five minutes.

---

## Points to Remember

- **A process is a running program instance identified by a PID**, with a parent (PPID) it was forked from; `ps`/`top`/`htop` show you what's running, as whom, and in what state (including the real technical state `Z` for zombie) — almost always your first move when a service "isn't working."
- **systemd is PID 1** on modern Linux — it boots the rest of userspace in dependency order and supervises long-running services for as long as the box is up, restarting them per policy (`Restart=`, `RestartSec=`, `StartLimitBurst=`) rather than just leaving them dead.
- **A unit file's three sections do distinct jobs**: `[Unit]` describes relationships to other units (`After=`, `Wants=`), `[Service]` describes how to run and supervise the process (`Type=`, `ExecStart=`, `User=`, `Restart=`), and `[Install]` only matters for `systemctl enable` (`WantedBy=`) — a unit missing `[Install]` will start fine manually but silently fail to wire itself into boot.
- **`systemctl status` and `journalctl -u <unit>`** are the first two commands to run against any misbehaving service — status for current state and a quick recent-log glance, journalctl for the full timestamped story.
- **The permission model is owner/group/other × read/write/execute**, compactly written as octal (`640`, `755`, `600`); running a service as a dedicated least-privilege account instead of root is the standard mitigation against turning one service's bug into a full-host compromise — and a routine deploy step that resets file ownership/mode is one of the most common real causes of "it broke and nobody touched it."
- **Package managers (`apt`/`dpkg` on Debian-family, `yum`/`dnf`/`rpm` on RHEL-family) solve dependency resolution, versioning, and reproducibility** — the architect-level trade-off is pinning exact versions for reproducibility (with a scheduled, active process to roll pinned versions forward) versus always-latest for automatic security patches at the cost of reproducibility.
- **The Core/Pro framing applies here too:** knowing the four commands (`ps`, `systemctl status`, `ls -l`, `apt`/`yum`) is Core-path fluency every developer needs; designing restart policy, resource limits, and version-pinning strategy for a whole fleet of services is the Pro-path, architect-owned extension — this session's project builds exactly that.

---

## Quick Check: Fill in the Blanks

1. The process with PID __________ is the first process the kernel starts at boot, and every other process descends from it.
2. A process that has exited but whose parent hasn't yet called `wait()` to collect its exit status is in the __________ state, shown as `Z` in `ps` output.
3. In a systemd unit file, the __________ section only affects what happens when you run `systemctl enable`, via a directive like `WantedBy=multi-user.target`.
4. `systemctl status` showing `Active: failed (Result: start-limit-hit)` means the service crashed repeatedly and hit its `StartLimitBurst`/`StartLimitIntervalSec` cap, and needs `systemctl __________ <unit>` before it can be started again.
5. The octal permission mode `640` corresponds to `rw-r-----`, meaning the owner can read and write, the group can only __________, and other has no access at all.
6. A package manager solves dependency resolution, versioning, and __________ installs — the same package and version producing the same result on any machine.

**Answers:** 1. 1 — 2. zombie — 3. [Install] — 4. reset-failed — 5. read — 6. reproducible

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.1-quiz.md`](../../assessments/quizzes/week-02/session-2.1-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.1-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through, step by step, how you'd debug a systemd service that's supposed to be running but isn't — what's the first command you run, and what are you looking for?"*
2. *"Explain what a zombie process actually is, technically, and why a system slowly accumulating them is a real bug, not just a cosmetic `ps` artifact."*
3. *"Why would you create a dedicated system account for a service instead of just running it as root? What's the actual failure mode you're protecting against?"*
4. *"A service unit file has `Restart=on-failure` and `RestartSec=5` but no `StartLimitBurst`. What can go wrong, and why did systemd's designers add that limit in the first place?"*
5. *"You're deciding whether to pin exact package versions in production or always take the latest. Walk me through the trade-off and what you'd actually recommend."*

---

## Core path — guided activity

**Debug the Broken Unit File.** You'll be given a systemd unit file for a small monitoring agent that fails to start, along with the script it's supposed to run. Using `systemctl status`, `journalctl`, and direct inspection of the user/permissions involved, you'll diagnose the exact cause (a misconfigured `User=` directive) and fix it. Full instructions: [`codebase/exercises/week-02/session-2.1/`](../../codebase/exercises/week-02/session-2.1/).

## Pro path — extended challenge

You'll design a systemd unit from scratch for a deliberately "flakier" service — one that occasionally hangs or leaks memory — choosing and justifying a restart policy (`Restart=`, `RestartSec=`, `StartLimitIntervalSec=`/`StartLimitBurst=`) and resource limits (`MemoryMax=`, `CPUQuota=`), and explicitly reasoning through the trade-off between restarting aggressively (fast recovery, but can mask a real underlying bug and cause repeated data loss mid-task) versus restarting conservatively (safer for in-flight work, slower recovery, more pages).

## What's next

Session 2.2 — **Networking Fundamentals** — moves from a single Linux box to how it talks to everything else: TCP/IP, DNS, and load balancers, from a systems-operations perspective.
