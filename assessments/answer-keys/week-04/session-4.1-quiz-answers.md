# Session 4.1 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

A container is a regular Linux process running on the host's single, shared kernel — there is no second kernel, no hypervisor, no virtualized hardware involved. Namespaces give that process an isolated *view* of system resources (its own process tree, network stack, filesystem mount view); cgroups limit and account for the actual physical resources (CPU, memory, I/O) that process is allowed to consume. If a learner picks A, flag the "lightweight VM" misconception directly and correct it before moving on — it's the single most consequential misunderstanding this session exists to fix.

---

**2. Grading guidance**

A strong answer states the core distinction clearly: **namespaces control what a process can see** (an isolated view of some global resource the kernel already manages), while **cgroups control how much of the host's real, physical resources a process is allowed to use** (and provide the accounting for it). Acceptable concrete examples include:

- Namespace example: PID namespace (a container's main process appears as PID 1 and can't see host or sibling-container processes), network namespace (its own network stack/ports), or mount namespace (its own filesystem view).
- Cgroup example: a memory limit (`--memory=512m`) that the kernel enforces by killing a process that exceeds it, or a CPU quota/share limiting how much CPU time a process gets.

Full credit requires both mechanisms correctly distinguished with one valid, concrete example each. Partial credit if the distinction is directionally right but the example given for one is actually describing the other mechanism (a common mix-up: describing a memory *namespace* — which doesn't meaningfully exist as isolation the way PID/network/mount do — instead of a memory cgroup limit).

---

**3. Answer: C**

VMs virtualize hardware and each VM boots a fully separate, independent kernel — a much stronger, harder-to-breach isolation boundary, since an attacker generally has to escape the hypervisor itself to affect a sibling VM or the host. Containers share the host's one kernel, so a severe kernel-level vulnerability is a categorically larger potential attack surface across containers on the same host than the hypervisor boundary is across VMs. This is a real, honest trade-off, not a reason to avoid containers — it's exactly why container security (image scanning, non-root users, minimal base images) is its own discipline, covered in Session 4.3.

---

**4. Grading guidance**

A strong answer explains that a running container's writable layer is ephemeral state sitting on top of the immutable image it was started from — editing a file inside a running container changes only that container's own disposable layer, not the image. Restarting a container does not rebuild it from the image and does not persist that writable-layer edit across a restart in general (and definitely not across removing and recreating the container) — the fix simply lived in state that was never written back into a durable, versioned artifact. The correct fix: make the change in the Dockerfile (or in whatever files get copied into the image at build time), rebuild the image, and run a new container from the rebuilt image — the change then persists because it's now part of the template, not part of one disposable instance's private state.

Partial credit if the answer correctly identifies "the fix wasn't saved to the image" without using the words "image" or "writable layer" specifically, as long as the mechanism (ephemeral container state vs. durable image) is clearly understood.

---

**5. Grading guidance**

A strong answer identifies that the developer's laptop had a newer `glibc` (or equivalent system runtime library) than the production host, and that the compiled C-extension dependency was built/linked against a version of that library not present on the older production host — a difference in an *implicit*, undeclared OS-layer dependency, not anything visible in the application's own code or dependency manifest. It should then explain that a Dockerfile-built image bakes in a specific, pinned base OS layer (and therefore a specific, fixed `glibc` version) at build time, and that the same `pip install` step runs *inside that image*, against that same fixed library version — so whatever gets compiled or selected at build time is guaranteed to match what's present when the container actually runs in production, regardless of what the laptop that originally built or tested the code happened to have installed.

Partial credit if the answer identifies "a system library version mismatch" generally without naming `glibc` specifically, as long as it correctly explains that the image packages the OS-layer dependency, not just the application code.

---

**6. Grading guidance**

A strong answer names **cgroups** specifically as the enforcing mechanism (not namespaces) — the container's process (or process group) has been placed into a cgroup with a memory limit configured, and the kernel itself tracks that group's memory usage against the configured ceiling. When the process attempts to allocate memory beyond that ceiling, the kernel's out-of-memory (OOM) killer is invoked and typically terminates a process inside that specific cgroup (commonly the container's main process) to bring usage back under the limit — it does not, and cannot, affect processes outside that cgroup on the same host. A strong answer should be explicit that this is enforced by the kernel directly, not by Docker polling usage and reacting after the fact.

Partial credit if the answer correctly identifies that the container gets killed/restarted but attributes the enforcement to "Docker" generically rather than the kernel's cgroup accounting and OOM killer specifically.
