# Session 2.5 Quiz — Answer Key

## 1. Multiple choice

**Answer: B**

Many major ML/AI frameworks are written defensively: if they can't successfully initialize GPU execution (due to a driver/CUDA/framework version mismatch), they fall back to running on the CPU rather than raising a hard error, because a working — if slow — result is often preferred over a crash. That defensiveness is exactly what makes "the code ran and produced output" an unreliable signal of correct GPU configuration. (A) and (D) are the opposite of true; (C) is a nonsensical absolute.

## 2. Multiple choice

**Answer: C**

The installed NVIDIA driver sets a ceiling on the maximum CUDA version it supports — a framework wheel compiled against a CUDA version above that ceiling cannot run correctly against that driver. (A), (B), and (D) describe things the driver doesn't determine.

## 3. Short answer

**Model answer:** `nvidia-smi`'s process list shows every process currently holding GPU memory, identified by process ID (PID), alongside how much GPU memory each one is using. `ps` alone can tell you what processes are running on the CPU/OS level and whether a given PID still exists, but it has no visibility into GPU memory allocation at all. A concrete question the process list answers that `ps` can't: whether a job that crashed uncleanly is still holding GPU memory even though its process has disappeared from `ps` — or, on a shared box, which specific process (cross-referenced by PID) is actually consuming the card's memory right now, which is essential for diagnosing "who is hogging the GPU" on a multi-tenant host.

**Grading guidance:** Full credit requires naming the PID-to-memory mapping specifically and at least one concrete scenario `ps` can't resolve on its own (leaked memory from a crashed process, or identifying the actual memory-heavy process on a shared machine).

## 4. Short answer

**Model answer:** The two outcomes are: (1) a clean, loud failure, where the framework raises an explicit error (e.g., "CUDA not available") because it can't load or initialize the CUDA runtime it needs; and (2) a silent fallback, where the framework detects it can't use the GPU and transparently switches to running on the CPU instead, with no exception, no error log line, and no indication anything is wrong — just a dramatic, unexplained slowdown. The silent fallback is far more dangerous in production because it produces no signal that would prompt anyone to investigate: the job completes, the output is correct, and the only symptom is performance that looks like ordinary slowness rather than a misconfiguration, which is much easier to root-cause-miss for a long time.

**Grading guidance:** Full credit requires distinguishing the two outcomes clearly and explaining specifically why the silent case is dangerous — that it produces no error at all, not just that it's "slower."

## 5. Scenario

**Model answer:**

(a) The first thing to check is whether the GPU is actually being utilized while the job runs — re-run a short version of the job (or check logs/monitoring from the original run if available) while watching `nvidia-smi` on a loop (e.g. `nvidia-smi -l 2`) and look at the GPU utilization percentage. If it sits at or near 0% the entire time the job is supposedly using the GPU, that confirms the GPU was never actually doing the work, rather than the GPU simply being slow.

(b) If that check confirms the GPU wasn't used, the most likely underlying cause is a driver/CUDA/framework version mismatch: the installed framework build (e.g. a PyTorch wheel) was compiled against a CUDA version that the currently installed NVIDIA driver doesn't support, so the framework silently fell back to CPU execution instead of raising an error. Confirming this means comparing the driver's supported CUDA ceiling (visible in `nvidia-smi`'s header) against the CUDA version the installed framework build actually requires, and checking NVIDIA's compatibility matrix for those specific versions.

**Grading guidance:** Full credit requires (1) naming `nvidia-smi` utilization monitoring during the run as the diagnostic step, not just "check the logs," and (2) identifying a driver/CUDA/framework version mismatch as the likely cause, with the silent-CPU-fallback mechanism named explicitly.

## 6. Multiple choice

**Answer: B**

Container isolation (namespaces, cgroups) predates mainstream GPU compute workloads and has no built-in concept of a GPU; the device files and driver libraries needed to reach the physical card aren't exposed inside a container unless a GPU-aware runtime bridge — the NVIDIA Container Toolkit or equivalent — explicitly wires them in. (A), (C), and (D) are all factually incorrect.
