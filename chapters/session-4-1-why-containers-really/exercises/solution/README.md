# Solution & Reference Walkthrough: Inspect Process Isolation, Directly

This exercise has no bug to fix — `inspect_isolation.py` and the `Dockerfile`
here are identical to the exercise's own copies. The "solution" is the
worked-through comparison below: representative output from both runs, and
an explicit explanation of what each difference is actually showing you.

## Direct run, on a real Linux host

```
$ python inspect_isolation.py

============================================================
Isolation inspection report
============================================================

--- Process identity ---
PID (this process):        48213
PPID (parent process):     48190
Hostname:                  build-host-03
Platform:                  Linux 6.5.0-generic
Python:                    3.11.6

--- /proc/self inspection (Linux only) ---
Pid:         48213
PPid:        48190
Uid:         1000    1000    1000    1000
Gid:         1000    1000    1000    1000
Threads:     1

cgroup membership for this process:
  0::/user.slice/user-1000.slice/session-2.scope

  cgroup path mentions a container runtime: no

/.dockerenv present: False (a common, informal signal that this process is
inside a Docker container -- not a kernel guarantee, just a file Docker
happens to leave behind)

Mounts visible to this process: 41
  (Run this on your host vs. inside the container and compare the count --
   the container's mount namespace almost always sees far fewer mounts than
   a real host does, because it has its own private view of the filesystem tree.)

Done.
```

Notice: a real, large-looking PID (48213), a `cgroup` path scoped to the
user's login session (`user.slice`/`session-2.scope`) with no container
runtime mentioned, `/.dockerenv` absent, and a mount count in the dozens —
this is an ordinary process on a general-purpose Linux host.

## Containerized run

```
$ docker build -t isolation-demo .
$ docker run --rm isolation-demo

============================================================
Isolation inspection report
============================================================

--- Process identity ---
PID (this process):        1
PPID (parent process):     0
Hostname:                  a3f9c21b7e4d
Platform:                  Linux 6.5.0-generic
Python:                    3.11.6

--- /proc/self inspection (Linux only) ---
Pid:         1
PPid:        0
NSpid:       48901   1
Uid:         0    0    0    0
Gid:         0    0    0    0
Threads:     1

cgroup membership for this process:
  0::/docker/a3f9c21b7e4d8f9012ab34cd56ef7890abcd1234ef5678901234abcdef567890

  cgroup path mentions a container runtime: yes

/.dockerenv present: True (a common, informal signal that this process is
inside a Docker container -- not a kernel guarantee, just a file Docker
happens to leave behind)

Mounts visible to this process: 15
  (Run this on your host vs. inside the container and compare the count --
   the container's mount namespace almost always sees far fewer mounts than
   a real host does, because it has its own private view of the filesystem tree.)

Done.
```

## What each difference actually shows

- **PID 1, PPID 0** — this is the **PID namespace** at work. Inside its own
  namespace, the container's main process is PID 1, with no visible parent
  (its real parent, the container runtime, lives outside this namespace and
  is invisible to it). `NSpid: 48901  1` is the giveaway: read left to right,
  it's the same process's PID as seen from each nested PID namespace,
  outermost first — the host genuinely sees PID 48901 for this process (a
  perfectly ordinary-looking PID, visible in `docker top` or the host's own
  `ps aux`), while the process itself, inside its own namespace, sees itself
  as PID 1. Both numbers are equally "real" — they're just two different
  namespaces' views of the same underlying kernel task.
- **Hostname `a3f9c21b7e4d`** — the **UTS namespace** gives the container its
  own hostname, defaulting to a truncated container ID, completely
  independent of the host's actual hostname.
- **`cgroup membership` mentioning `/docker/<container-id>`** — this is a
  **cgroup**, not a namespace, and it's exactly the group the kernel is using
  to enforce and account for this container's CPU/memory limits (or the
  absence of any explicit limit, in this default `docker run` with none
  specified).
- **`Uid`/`Gid` showing `0 0 0 0`** — this container's process is running as
  root *inside the container* by default (this minimal image sets no
  `USER` directive) — Session 4.3 covers exactly why that default is a real
  security concern and how to avoid it; noticing it here is the seed for
  that later lesson, not something to fix in this exercise.
- **Mount count dropping from 41 to 15** — the **mount namespace** gives the
  container a private, much smaller filesystem view, built from the image's
  layers rather than the host's full, general-purpose filesystem tree.

## If you ran this on Windows or macOS

Your direct run skipped the `/proc/self` section entirely (expected — `/proc`
is Linux-specific), but your containerized run still produced the full
Linux-only report. That's because Docker Desktop runs Linux containers
inside a small, dedicated Linux VM under the hood — the *container* always
sits on a real Linux kernel, even when your host OS itself isn't Linux. The
core lesson doesn't change: the container's isolation facts (PID 1, its own
hostname, its own cgroup, its own mount view) come from the Linux kernel
underneath it, not from anything Windows- or macOS-specific.
