# Exercise: Inspect Process Isolation, Directly

**Session:** 4.1 — Why Containers, Really
**Format:** Hands-on, ~20 minutes (needs Docker installed and running)
**Files:** `inspect_isolation.py` (the script — don't edit it), `Dockerfile` (packages it)

---

## Why this exercise

This chapter's whole argument is that a container is a normal Linux process wearing namespaces and cgroups, not a lightweight VM. The best way to believe that isn't to read it again — it's to run the *exact same* script twice, once directly on your machine and once inside a container built from the provided Dockerfile, and look at where the two outputs genuinely diverge. Nothing in `inspect_isolation.py` special-cases "am I in a container" — it just asks the OS the same honest questions both times.

## The task

**1. Run it directly on your host.**

```
python inspect_isolation.py
```

Note the PID, PPID, and hostname it reports. If you're on Linux, also note the `/proc/self/status`, `/proc/self/cgroup`, `/.dockerenv`, and mount-count sections. If you're on Windows or macOS, you'll see a graceful skip message instead — that's expected, not a bug; `/proc` is a Linux-kernel-specific interface.

**2. Build the image and run it as a container.**

```
docker build -t isolation-demo .
docker run --rm isolation-demo
```

**3. Compare the two outputs side by side.** Specifically look at:

- **PID/PPID** — inside the container, the script almost always reports PID 1 (or a very low number) — the container's main process is PID 1 *inside its own PID namespace*, even though the host's own `docker top` or `ps aux` shows a completely different, ordinary-looking real PID for that same process.
- **Hostname** — the container's hostname is a short, container-ID-derived string, not your machine's real hostname. That's the UTS namespace at work.
- **`/proc/self/cgroup`** — inside the container, this path will reference the container/runtime; run the script directly on a Linux host (outside any container) and the same file looks very different.
- **`/.dockerenv`** — present inside the container, absent on your bare host. It's an informal signal Docker leaves behind, not a kernel-level guarantee — worth noting the difference between "a file happens to exist" and "the kernel enforces this," since only the namespace/cgroup facts are the latter.
- **Mount count** — the container almost always sees dramatically fewer mounts than a real host does, because its mount namespace gives it a private, much smaller view of the filesystem tree.

**4. (If you're on Windows/macOS)** Notice that step 1 skips the Linux-only section entirely, but step 2 doesn't — Docker Desktop runs Linux containers inside a lightweight Linux VM under the hood, so the *container* always has a real Linux kernel underneath it to answer these questions, even if your host OS doesn't.

## What "done" looks like

You should be able to state, in your own words, at least two concrete differences between the direct-run output and the containerized-run output, and explain *which specific namespace* (PID, UTS, mount) is responsible for each one — not just "it looked different."

## Checking your work

Compare your observations against [`codebase/solutions/week-04/session-4.1/README.md`](../../../solutions/week-04/session-4.1/README.md), which includes a full worked-through example of both outputs and an explanation of each difference.

## Pro path

If you want the harder version of this exercise — reasoning about what changes when this same container runs on a shared host alongside several *other* containers, and how cgroup limits stop one from starving the rest — see this session's project: [`chapters/session-4-1-why-containers-really/project/`](../../../../chapters/session-4-1-why-containers-really/project/).
