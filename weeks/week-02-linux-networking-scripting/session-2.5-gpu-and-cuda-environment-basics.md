# Session 2.5: GPU & CUDA Environment Basics

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 2.1 through 2.4 gave you the standard operational toolbox: processes, systemd, file permissions, package management, networking, shell scripting, Python for ops. Every one of those skills transfers directly to a machine with a GPU in it — a GPU-hosting box is still a Linux box, still has processes, still has logs, still gets provisioned the same way. But it also carries an entire second operational surface that a CPU-only host simply doesn't have, and if you walk up to a GPU machine armed only with your CPU-era mental model, you will misdiagnose the first real problem you hit.

That second surface is the subject of this session: the NVIDIA driver, the CUDA toolkit, and the alignment between them and whatever ML/AI framework is actually running on top. This isn't deep GPU programming — you don't need to write a CUDA kernel to operate AI infrastructure, any more than you need to write a TCP stack to operate a network. What you need is the operator's mental model: what a GPU actually is from the OS's point of view, how to read its most important diagnostic tool, and how the specific version-alignment problem this stack creates produces failures that look nothing like their actual cause. Week 4 covers packaging model artifacts into containers, Week 5 covers scheduling GPU workloads in Kubernetes, and Week 6 covers model serving at scale — all three assume you already have this chapter's foundation.

---

## Part 1: A GPU Is Not Just a Faster CPU

### The mental model that breaks

For every other kind of workload you've operated so far, "the code runs" has been close to the whole story. A Python script either has the interpreter and its libraries installed or it doesn't; a web service either binds its port or it doesn't. Once dependencies are satisfied, execution is fairly uniform — the CPU is the CPU, and the operating system mediates every program's access to it in the same well-worn way.

A GPU breaks that uniformity in a specific way: it is not a peripheral the CPU merely talks to, the way a disk or a network card is. It's a second, largely independent processor, with its own memory — VRAM, physically separate from system RAM — and its own execution model. Code that wants to run *on* the GPU rather than just *alongside* it has to be compiled or interpreted through a completely separate stack: a low-level driver that lets the operating system talk to the physical card at all, and a parallel computing platform — CUDA, for NVIDIA hardware — that sits on top of the driver and gives frameworks like PyTorch or TensorFlow a way to actually schedule work onto the GPU's thousands of cores.

### What is... the driver/CUDA/framework stack?

Three layers, each with its own version number, each depending on the one below it:

1. **The NVIDIA driver** — kernel-level software that lets Linux see the physical GPU at all, allocate its memory, and schedule work on it. This is the lowest layer, closest to the hardware.
2. **The CUDA toolkit** — NVIDIA's parallel computing platform, built on top of the driver, that exposes a programming interface for running general-purpose compute on the GPU. A given driver version supports CUDA up to some maximum version — newer drivers support newer CUDA; an old driver cannot magically support a CUDA version released after it.
3. **The framework build** — PyTorch, TensorFlow, JAX, and similar libraries ship pre-compiled binary wheels, and each wheel is compiled against a *specific* CUDA version. A PyTorch wheel built against one CUDA version does not automatically work correctly against a different one just because "CUDA is installed somewhere on the box."

For all three of these to work together, they don't just need to individually be *present* — they need to be mutually compatible, and the compatibility runs in one direction: the framework build needs a CUDA version at or below what the installed driver supports, and the CUDA toolkit version the framework was compiled against needs to actually be the one available at runtime. NVIDIA publishes a compatibility matrix mapping driver versions to supported CUDA versions; the specific numbers change over time as new hardware and toolkit versions ship, so the operational habit that matters is checking that matrix for the versions actually in play in front of you, not memorizing a pinned set of numbers that will go stale.

### Why this produces confusing failures

Here's the part that actually costs teams time: a mismatch anywhere in this stack rarely produces an error message that points at the real cause. "The code runs" is not sufficient evidence that anything is configured correctly, because a framework can import successfully, initialize successfully, and then either fail with a generic-sounding CUDA error, or — worse, and covered in Part 3 — not fail at all, just silently run on the CPU instead, dramatically slower, with no error whatsoever. A CPU-only mental model has no equivalent of this failure shape: ordinary software either has its dependencies or it doesn't, and if it doesn't, it fails immediately and loudly. GPU workloads can fail *quietly*, and that single fact is the reason this session exists.

---

## Part 2: `nvidia-smi` — Reading the One Tool That Tells You the Truth

### What is... `nvidia-smi`?

`nvidia-smi` (NVIDIA System Management Interface) is the command-line tool that ships with the NVIDIA driver and reports on the state of every GPU the driver can see: what driver and CUDA version are installed, how busy each GPU currently is, how much of its memory is in use, and which processes are using it. It is, without much competition, the single most important diagnostic command for GPU operations — the equivalent of `top` or `htop` for a CPU-bound host, except it also tells you something `top` never could: whether the thing you *think* is using the GPU actually is.

Running `nvidia-smi` with no arguments prints a summary table. The header block reports the installed driver version and the maximum CUDA version that driver supports — this is the first thing worth checking any time something GPU-related misbehaves, because it's the ceiling everything else in the stack has to fit under. Below that, one row per physical GPU shows:

- **GPU utilization (%)** — how busy the GPU's compute cores are *right now*, sampled over a short recent window. This is the number that answers "is the GPU actually doing anything," and it is easy to misread: a GPU can sit at 0% utilization while a process is actively holding memory on it, which is a completely different problem (see below) from a GPU that's genuinely idle.
- **Memory used / total** — how much of the card's VRAM is currently allocated, out of its total capacity. Frameworks like PyTorch often allocate a large chunk of memory up front and hold onto it even between batches, so high memory usage on its own doesn't automatically mean something is wrong — but memory usage that only ever climbs and never comes back down across multiple jobs is the classic signature of a leak.
- **Temperature and power draw** — useful for catching thermal throttling or a card that's about to hit a power limit, less central to the day-to-day debugging this session focuses on, but worth knowing they're there.

A second section, the **process list**, is arguably the more operationally useful half of the output: it lists every process currently holding GPU memory, by PID, alongside how much memory each one is using. This is what actually answers "which job is hogging the card" or "did that job I killed five minutes ago actually release its GPU memory" — a process can disappear from `ps` and still be holding VRAM if it crashed uncleanly, and `nvidia-smi`'s process list is the only place that shows up.
Put together, `nvidia-smi` answers three questions no other standard Linux tool can:

1. **Is the GPU actually being used?** — Check utilization percentage over a few samples (`nvidia-smi` can run on a loop with `-l`), not just a single snapshot, since utilization is bursty for most real workloads.
2. **Is a process leaking GPU memory?** — Compare memory-used across runs of the same job; memory that keeps climbing and never releases between iterations is a leak, not normal variation.
3. **Which process is hogging the card?** — Cross-reference the process list's PID column against `ps` to find out what that PID actually is, especially useful on a shared, multi-tenant GPU box (a pattern Week 6 covers in depth for shared clusters).

---

## Part 3: The Version-Alignment Problem, and the Silent Fallback That Makes It Dangerous

### Two failure shapes, and only one of them is loud

When the driver/CUDA/framework stack is misaligned, there are really two distinct outcomes, and they have very different levels of danger.

**The clean failure.** A framework detects that it cannot use the GPU at all — the CUDA runtime library it needs isn't present, or its version is incompatible with the driver — and raises an explicit error, often something along the lines of "CUDA not available" or a library-load failure at import time. This is the *good* outcome, in the sense that it's loud: someone notices immediately, checks `nvidia-smi`'s reported driver/CUDA version against what the framework was built for, and fixes it before anything ships.

**The silent fallback.** This is the outcome worth genuinely worrying about. Most major frameworks are written defensively: if they can't successfully initialize GPU execution, many will fall back to running on the CPU instead of crashing outright, because a working (if slow) result is often considered preferable to a hard failure. That defensiveness is exactly what turns a version mismatch into a production incident nobody notices for a while — the job *runs*. It produces correct output. There's no exception, no stack trace, no red line in any log. It's just running on the CPU the entire time, at a small fraction of the throughput anyone was expecting, and every symptom of that looks identical to "this workload is just slow" — a vague, hard-to-triage category that rarely gets root-caused back to "the GPU was never actually being used" unless someone specifically thinks to check.

### Why this specifically happens

The most common concrete trigger: someone installs a framework build compiled against one CUDA version onto a machine whose driver only supports an older, incompatible CUDA version — or, just as commonly, a container image baked with one CUDA version gets scheduled onto a host with a mismatched driver. In both cases, the framework's own CUDA runtime dependency can't be satisfied by what's actually available on the machine at runtime, and depending on exactly which layer fails, you land in either the clean-failure or the silent-fallback bucket.
The practical discipline this creates: never treat "the job finished and produced output" as proof a GPU-dependent workload actually used the GPU. The only trustworthy confirmation is checking utilization in `nvidia-smi` *while the job is running*, and separately confirming from within the framework itself that it sees the device it expects (most frameworks expose some form of "is a GPU device available" check at runtime) — a habit worth building now, because Part 4's worked scenario is exactly this failure mode, start to finish.

---

## Part 4: Containers Add a Layer — Why "It Runs in Docker" Isn't Automatic for GPUs

Week 4 goes deep on packaging model artifacts into containers, and Week 6 goes deep on GPU scheduling in Kubernetes — this section is deliberately just a preview of *why* GPU containers are a different problem, not the full mechanics.

An ordinary container shares the host kernel and gets isolated views of processes, network, and filesystem — nothing about that isolation model has any awareness of a GPU at all, because containers were designed years before GPU compute was a mainstream container workload. By default, a container has no path to the host's GPU: the device files and driver libraries the container would need to talk to the physical card simply aren't exposed inside it, so code that would happily use a GPU on the bare host silently has nothing to talk to once it's inside an unmodified container — another variant of the same silent-CPU-fallback problem from Part 3, just introduced by containerization instead of a version mismatch.

The fix is the **NVIDIA Container Toolkit** (or an equivalent GPU-aware container runtime configuration): it wires the container runtime up to expose the host's GPU devices and the matching driver libraries inside the container, so a process running in the container can see and use the GPU the same way a process running directly on the host could. Conceptually, that's the entire idea — a runtime-level bridge between an isolated container and hardware that isolation would otherwise hide. What changes in practice — which flags to pass, how Kubernetes device plugins expose GPUs to scheduled pods, how to avoid oversubscribing a shared card — is real depth this session isn't trying to cover; file it away as "containers need an explicit bridge to reach a GPU, ordinary containers don't have one by default," and Weeks 4 through 6 will build the rest.

---

## Worked Scenario: The Training Job That Finished On Time and Meant Nothing

A team kicks off a fine-tuning job on a GPU-equipped host. It completes without a single error. Loss goes down. The output model file is the expected size and loads correctly. Everything about the run *looks* successful — except it took eleven hours, and the same job on the same hardware took forty minutes the last time anyone ran it.

The team's first instinct is to suspect the data — maybe this run had more examples, or longer sequences. That's a reasonable first guess, and it's wrong, so it's worth walking through the actual diagnostic path rather than the first guess.

**Step one: check whether the GPU was actually busy during the run.** Since the job already finished, they re-run a short version of it and watch `nvidia-smi -l 2` (refreshing every two seconds) in a second terminal. The GPU utilization column sits at 0% the entire time. That's the smoking gun — not "the GPU is slow," but "the GPU was never doing anything at all."

**Step two: confirm what the framework thinks it's running on.** Inside the training script (or a one-line interactive check), they query the framework's own device visibility — most frameworks expose a simple call that reports whether a CUDA-capable device is visible and being used. It reports no GPU device available. So the framework itself silently decided there was nothing to use, and fell back to the CPU exactly as described in Part 3 — with zero errors raised, because that's precisely the failure mode that makes this dangerous.

**Step three: find out why the framework can't see the GPU.** They check the installed driver and its supported CUDA ceiling by reading the header of `nvidia-smi`'s output, then separately check which CUDA version the installed framework build was actually compiled against (frameworks typically expose a version-check function or a manifest for exactly this purpose). The two don't line up — the framework wheel was built against a CUDA version newer than what the currently installed driver supports. Somewhere between when this environment was originally set up and now, either the framework got upgraded to a build compiled against a newer CUDA release, or the driver on this particular host was never brought up to the version the rest of the fleet runs, and nobody noticed because the training job "worked" every time — it just worked eleven hours instead of forty minutes.

**Step four: fix the actual mismatch, not the symptom.** The fix is to bring the driver and the framework build back into alignment — either install a framework build compiled against a CUDA version the current driver supports, or upgrade the driver to a version whose supported CUDA ceiling covers what the framework needs — checked against NVIDIA's current compatibility matrix for the exact versions involved, not against a number memorized from a year-old blog post. After the fix, `nvidia-smi -l 2` during a re-run shows utilization jumping to the high double digits within seconds of the job starting, and the same job that took eleven hours finishes in well under an hour.

The lesson this scenario is built to teach: "the job finished successfully" is not evidence a GPU workload used the GPU. Only checking utilization *during* the run, and cross-checking the framework's own reported device visibility against the driver's actual capability, tells you the truth — and this exact diagnostic sequence, run against fixture data instead of a real GPU, is what this session's exercise has you build.

---

## Points to Remember

- **A GPU is a separate processor with its own memory (VRAM) and its own driver stack** — "the code runs" is not sufficient evidence anything is configured correctly, unlike ordinary CPU-bound software.
- **The stack has three layers that must stay mutually compatible** — the NVIDIA driver (sets a maximum supported CUDA version), the CUDA toolkit, and the framework build (compiled against a specific CUDA version) — check NVIDIA's compatibility matrix for the exact versions in play, don't assume any specific version pairing is permanently true.
- **`nvidia-smi` is the essential diagnostic tool** — its header shows driver/CUDA version, and its body shows per-GPU utilization %, memory used/total, and a process list mapping PIDs to GPU memory usage.
- **A version mismatch can fail two ways** — a clean, loud failure ("CUDA not available"), or a silent fallback to CPU that produces correct output at a fraction of the expected speed with zero errors raised. The silent case is the genuinely dangerous one.
- **"The job finished" is never proof the GPU was used** — only checking utilization during the run, and the framework's own reported device visibility, actually confirms it.
- **Containers need an explicit bridge (the NVIDIA Container Toolkit or equivalent) to reach the host's GPU** — ordinary container isolation hides the GPU by default; full mechanics come in Weeks 4–6.

---

## Quick Check: Fill in the Blanks

1. A GPU has its own separate memory, called __________, distinct from system RAM.
2. The NVIDIA driver version determines the maximum __________ version that driver supports.
3. The single most important command-line diagnostic tool for GPU operations is __________.
4. In `nvidia-smi`'s output, the __________ list maps process IDs to how much GPU memory each one is using.
5. The dangerous failure mode where a framework can't use the GPU but keeps running correctly on the CPU instead of raising an error is called a __________.
6. A GPU-enabled container needs the NVIDIA __________ (or an equivalent) to expose the host's GPU devices inside the container.

**Answers:** 1. VRAM — 2. CUDA — 3. nvidia-smi — 4. process — 5. silent fallback (to CPU) — 6. Container Toolkit

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.5-quiz.md`](../../assessments/quizzes/week-02/session-2.5-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.5-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why does a version mismatch anywhere in the driver/CUDA/framework stack sometimes produce no error at all, just bad performance?"*
2. *"Walk me through what you'd check in `nvidia-smi`'s output to determine whether a running job is actually using the GPU."*
3. *"What's the difference between high GPU memory usage being normal versus being a leak, and how would you tell them apart?"*
4. *"Why doesn't a container automatically get access to the host's GPU the way it gets access to the host's CPU?"*
5. *"A training job finishes successfully but takes far longer than expected. What's your diagnostic path?"*

---

## Core path — guided activity

**GPU Health Checker.** You'll write a small, offline Python script that parses `nvidia-smi`-style output (using realistic fixture data via a `--simulate` mode, so it runs without a real GPU) and flags specific conditions: memory usage above a configurable threshold, and a process holding GPU memory that looks abandoned. Full instructions: [`codebase/exercises/week-02/session-2.5/`](../../codebase/exercises/week-02/session-2.5/).

## Pro path — extended challenge

You'll extend the parser to track GPU utilization across multiple simulated snapshots over time and flag a sustained-but-low utilization pattern — a real, cost-relevant signal that a GPU is under-utilized and may be wasted spend, a theme Week 11's FinOps content returns to in full.

## What's next

Session 2.6 — **Week 2 Lab: Mini Build Day** — brings everything from this week together into one Bash+Python toolkit that audits a host's readiness for both a standard service and a GPU workload, including the driver/CUDA checks this session introduced.
