# Session 4.1 Quiz: Why Containers, Really

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Which statement most accurately describes what a container actually is at the kernel level?

A. A lightweight virtual machine, running its own minimal guest kernel on top of a hypervisor
B. A regular Linux process, running on the host's one shared kernel, with namespaces controlling what it can see and cgroups controlling what it can use
C. A statically compiled binary that has no dependency on any operating system at all
D. A snapshot of an entire virtual disk, mounted read-only at boot

---

**2. (Short answer)** Explain the difference between what a namespace controls and what a cgroup controls. Give one concrete example of each.

---

**3. (Multiple choice)** A team is deciding between running a new internal service as a container versus as a full VM, purely from an isolation-strength standpoint. Which statement is the most accurate?

A. Containers provide stronger isolation because each container gets its own kernel
B. VMs and containers provide identical isolation guarantees, since both use namespaces
C. VMs provide a stronger isolation boundary because each VM runs a fully separate kernel on virtualized hardware, while containers share the host's single kernel
D. Isolation strength is unrelated to whether a kernel is shared or not

---

**4. (Scenario)** A developer edits a configuration file directly inside a running container to test a fix, confirms the fix works, then restarts the container — and the fix is gone. Explain, using the image/container distinction, exactly why this happened, and what the developer should have done instead to make the fix permanent.

---

**5. (Short answer)** In the chapter's worked scenario, a Python service failed in production with a `GLIBC_2.29 not found` error, despite the exact same package version installing successfully on the developer's laptop. Explain what actually differed between the two environments, and specifically what a Dockerfile-built image packages that would have prevented this.

---

**6. (Scenario)** A container is deliberately given `--memory=256m` when it's started. The process inside it tries to allocate well beyond that limit. Explain, mechanistically, what actually enforces that limit and what typically happens to the process as a result — and name which of this session's two kernel mechanisms is responsible.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-04/session-4.1-quiz-answers.md`](../../answer-keys/week-04/session-4.1-quiz-answers.md)*
