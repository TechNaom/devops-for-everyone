# Session 2.5 Quiz: GPU & CUDA Environment Basics

Mixed format — multiple choice, short answer, and a scenario question.
Answer key: [`session-2.5-quiz-answers.md`](../../answer-keys/week-02/session-2.5-quiz-answers.md)

---

**1. (Multiple choice)** Why is "the code runs without an error" not sufficient evidence that a GPU workload is correctly configured?

A. It is sufficient evidence — if a GPU-dependent script runs without an error, it is always using the GPU.
B. Many frameworks fall back to running on the CPU when they can't use the GPU, producing correct output with no error raised at all, just far slower execution.
C. GPUs never raise errors under any circumstances, so this question doesn't apply.
D. GPU workloads always crash immediately if misconfigured, so a clean run is proof enough.

---

**2. (Multiple choice)** What does the NVIDIA driver version primarily determine?

A. The exact model of GPU installed in the machine.
B. The amount of VRAM physically present on the card.
C. The maximum CUDA version that driver supports — a framework build compiled for a newer CUDA version than the driver supports will not work correctly.
D. The number of processes allowed to use the GPU simultaneously.

---

**3. (Short answer)** Explain what `nvidia-smi`'s process list shows, and describe one real diagnostic question it can answer that `ps` alone cannot.

---

**4. (Short answer)** Describe the two possible outcomes when a framework's CUDA dependency can't be satisfied by what's actually installed on a machine, and explain why one of those outcomes is considered far more dangerous in production than the other.

---

**5. (Scenario)** A team's fine-tuning job finishes successfully, with correct output, but takes eleven hours instead of the usual forty minutes. There are no errors in any log. Walk through: (a) the first thing you'd check to confirm or rule out a GPU-usage problem, and (b) what specific version mismatch is the most likely underlying cause if that check confirms the GPU wasn't used.

---

**6. (Multiple choice)** Why doesn't an ordinary Docker container automatically have access to the host machine's GPU, even though it can access the host's CPU without any special configuration?

A. Containers are physically incapable of running any GPU-related code under any configuration.
B. Container isolation was designed without GPU compute in mind, so the device files and driver libraries needed to reach the GPU aren't exposed inside a container by default — a GPU-aware runtime bridge (like the NVIDIA Container Toolkit) is needed to expose them.
C. GPUs require a graphical display to function, which containers don't have.
D. Docker deliberately blocks GPU access for licensing reasons that only NVIDIA can override per-container.
