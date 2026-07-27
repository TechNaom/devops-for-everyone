# Session 6.2 Quiz: Storage in Kubernetes

Six questions, mixed format. Answer from memory first — the answer key is a
separate file so you can self-check honestly.

---

**1. (Multiple choice)** What happens to data written to a container's own
writable filesystem layer when that container is removed?

A. It's automatically migrated to whichever node the replacement Pod lands on.
B. It's deleted immediately — this is a deliberate property of how container filesystems are built, not a bug.
C. It's preserved for 24 hours in case the Pod is rescheduled onto the same node.
D. It's preserved as long as the Deployment (not just the Pod) still exists.

---

**2. (Short answer)** Explain the division of responsibility between a
PersistentVolume and a PersistentVolumeClaim — who typically creates each
one, and why does a Pod spec reference the claim rather than the volume
directly?

---

**3. (Scenario)** A distributed training job scales from one GPU worker Pod
to four. The first worker schedules and mounts its dataset volume fine. The
second, third, and fourth workers get stuck in `ContainerCreating` on
different nodes. The PVC in question was provisioned with access mode
`ReadWriteOnce`. Explain exactly why this is happening, and what access mode
change would fix it.

---

**4. (Multiple choice)** What is the primary purpose of a StorageClass and
dynamic provisioning?

A. It encrypts PersistentVolume data at rest automatically.
B. It lets a CSI provisioner create real backing storage and a matching PV automatically when a PVC requests that class, instead of requiring an admin to hand-author every PV in advance.
C. It restricts which namespaces are allowed to create PersistentVolumeClaims.
D. It converts a ReadWriteOnce volume into a ReadWriteMany volume automatically.

---

**5. (Short answer)** A team is running a 3-node vector database on
Kubernetes, where each node owns its own shard of the index and must not
lose track of which shard is which across restarts. Explain why a
Deployment is the wrong object for this and what a StatefulSet's
`volumeClaimTemplate` specifically provides instead.

---

**6. (Scenario)** You're designing storage for two workloads on the same
cluster: (a) a large shared dataset that ten GPU training worker Pods all
need to read concurrently, with nobody writing to it after it's staged, and
(b) a single stateful model-serving Pod's local embedding cache that only
that one Pod ever reads or writes. Specify the access mode you'd choose for
each, and explain what would go wrong operationally if the two were
swapped.

---

[Answer key](../../answer-keys/week-06/session-6.2-quiz-answers.md)
