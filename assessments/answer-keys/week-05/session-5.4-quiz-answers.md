# Session 5.4 Quiz Answers: Scheduling AI Workloads

---

**1. Answer: C.**
Memory is a non-compressible resource — a process either has the memory it's
requesting or it doesn't, there's no way to "slow down" an allocation the
way CPU time can be throttled. The moment usage crosses `limits.memory`, the
kernel's cgroup memory controller triggers an OOM kill: the container's
process is terminated immediately, with `kubectl describe pod` reporting
`OOMKilled` as the last termination reason. Nothing about memory limits is
advisory, and eviction (answer D) is a separate, node-level mechanism
triggered by overall node pressure, not by one container quietly exceeding
its own limit.

---

**2. Model answer.**
CPU is a *rate* resource — the kernel can hand out less of it over time
without ending the process, so the Linux CFS bandwidth controller enforces a
CPU limit by throttling: once a container has used its allotted CPU time
within a scheduling period, it's denied further CPU time until the next
period, and then resumes running exactly where it left off. Memory is a
*non-compressible* resource — there's no way to give a process "less" memory
mid-allocation the way you can give it less CPU time; it either has the
bytes it's asking for or it doesn't. So when a container crosses its memory
limit, the only enforcement mechanism available is to kill it outright (an
OOM kill) rather than throttle it. The practical consequence: a memory-limit
violation is a loud, visible crash; a CPU-limit violation is a silent
slowdown with no crash at all, which is why it's much easier to miss in
practice.

---

**3. Model answer.**
A Pod with no `requests` or `limits` on any container, for any resource, is
automatically classified **BestEffort** — the weakest QoS class Kubernetes
has. Under node memory pressure, the kubelet evicts Pods in a strict
priority order: BestEffort Pods first, then Burstable Pods (targeting the
ones exceeding their requests the most), and Guaranteed Pods only as an
absolute last resort. If the batch jobs on that same node had `requests`
and/or `limits` set (making them Burstable or Guaranteed), they were
protected ahead of the inference service purely because of its QoS class —
nothing about "importance" factors into the kubelet's eviction decision at
all. The fix isn't a bug fix; it's simply filling in a `resources` block
(ideally aiming for Guaranteed QoS on a genuinely important, latency-
sensitive service) so the scheduler and kubelet actually know to protect it.

---

**4. Model answer.**
CPU is a *compressible*, fine-grained resource — the kernel can hand out
CPU time in small slices (millicores) and can throttle a container smoothly
between its request and its limit, so "request less than you might burst
to" is a meaningful, safe pattern. GPUs, as extended resources, are treated
by Kubernetes as *integer, non-compressible* units — there is no built-in
mechanism to hand a container "80% of a GPU" for a while and then throttle
it back, the way CPU time-slicing works. Because there's no fractional or
throttled allocation model for a GPU, `requests` and `limits` collapse into
the same meaning: you either have claimed the whole unit or you haven't,
so Kubernetes requires them to be set equal for extended resources like
`nvidia.com/gpu`.

---

**5. Model answer.**
The fifth Pod does not error or get rejected — it is accepted by the API
server and sits in the **`Pending`** state indefinitely. `kubectl describe
pod` on it shows, in its Events section, a message from the scheduler along
the lines of `0/4 nodes are available: 4 Insufficient nvidia.com/gpu` —
every node it evaluated failed the GPU-availability filter because all 4
GPUs are already claimed in full by the running Pods. This is not a crash
and not something `kubectl logs` will show anything useful for, since the
container has never actually started. The team's real options: wait for one
of the four running jobs to complete and release its GPU claim (the Pod
will then schedule automatically with no intervention needed), or add GPU
capacity — provision a fifth GPU node, manually or via cluster autoscaling
if a GPU node pool is configured for it. Reducing demand (canceling or
deferring the job) is the third legitimate option if the work genuinely
isn't urgent.

---

**6. Model answer.**
By default, Kubernetes exposes GPUs to the scheduler as an integer, non-
subdivided extended resource via a device plugin (`nvidia.com/gpu`) —
there's no built-in concept of "GPU millicores" the way there is for CPU,
so a Pod requesting `nvidia.com/gpu: 1` claims an entire physical GPU
exclusively for as long as it runs, regardless of how much of that card's
compute or memory its workload actually touches. This is a deliberate
simplicity trade-off in the default scheduling model, not a hardware
limitation of GPUs themselves. Real approaches exist to get finer-grained
sharing on top of that default: NVIDIA's Multi-Instance GPU (MIG) feature
partitions certain supported GPU models at the hardware level into several
smaller, independent GPU instances that can each be scheduled separately;
separately, various vendor and community device-plugin extensions offer
time-slicing (multiple Pods sharing one physical GPU by taking turns) or
virtualization-based sharing. Both are additions layered on top of
Kubernetes' default whole-GPU model, with their own hardware/driver
requirements and trade-offs, not something you get automatically just by
writing `nvidia.com/gpu: 1` into a manifest.
