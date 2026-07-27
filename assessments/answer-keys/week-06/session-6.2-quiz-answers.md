# Session 6.2 Quiz — Answer Key

---

**1. Answer: B.**
A container's writable filesystem layer is deleted the instant the
container is removed — this is a deliberate design property of how
container images and their writable layer are constructed, not a bug or an
oversight. (A), (C), and (D) all describe some form of automatic data
survival that doesn't exist; nothing about a Deployment continuing to exist
preserves any individual Pod's local filesystem contents.

**2. Answer.**
A PersistentVolume represents real, physical storage capacity — an actual
disk, a network volume, a cloud block-storage volume — and is typically
provisioned by a cluster admin (directly, or automatically via a
StorageClass's provisioner). A PersistentVolumeClaim is a developer-facing
*request* for storage capability (how much, which access mode, which
storage class) made from inside a namespace, without naming any specific
backing volume. A Pod spec references the claim, not the volume, so that
the underlying storage implementation — which physical disk, which cloud
provider, which backend — can change without requiring any change to the
application's Pod spec; the claim is the stable, portable handle, and the
PV/PVC binding is what resolves it to an actual resource behind the scenes.

**3. Answer.**
`ReadWriteOnce` allows the volume to be mounted read-write by only one node
at a time. The first worker Pod's node claims that single mount slot; when
the second, third, and fourth workers are scheduled onto *different* nodes
and try to mount the same PVC, the mount fails because the volume is
already attached elsewhere — this shows up as Pods stuck in
`ContainerCreating`, not a crash or an error users would immediately
recognize as a storage problem. Since the actual workload only needs
multiple Pods to *read* the same dataset concurrently, with nobody writing
to it, the fix is provisioning the PVC as `ReadOnlyMany` instead (or
`ReadWriteMany` if some component does need to write into shared space),
which explicitly supports many nodes mounting the same volume at once.

**4. Answer: B.**
A StorageClass's whole purpose is dynamic provisioning: a CSI provisioner
automatically creates real backing storage and a matching PersistentVolume
the moment a PVC requests that class, removing a cluster admin from the
critical path of every individual volume request. (A) describes encryption
at rest, a separate and not automatic concern. (C) describes something
RBAC/ResourceQuota would govern, not a StorageClass. (D) is fabricated —
access mode is a property of the PV/PVC and the underlying storage's real
capability, not something a StorageClass converts after the fact.

**5. Answer.**
A Deployment's replicas are deliberately anonymous and interchangeable —
Pod names get random suffixes, and any replica can be killed and replaced
by an identical one with no concept of "replica #2 specifically." A vector
database where each node owns its own shard needs the opposite: stable
identity so a restarted node reliably comes back as "the same shard owner"
it was before, not a fresh, anonymous replacement. A StatefulSet's
`volumeClaimTemplate` provisions one *distinct* PVC per replica, following
a predictable naming pattern (`data-vector-db-0`, `data-vector-db-1`, ...),
and critically, if a specific replica (say `vector-db-1`) is deleted and
recreated, it reattaches to its own previous PVC — not a blank volume and
not another replica's data — which is exactly the guarantee a shardable
stateful system depends on and a Deployment structurally cannot provide.

**6. Answer.**
The shared training dataset (a) should be `ReadOnlyMany` — many GPU worker
Pods, on many different nodes, all need concurrent read access, and nobody
writes to it after staging, which is precisely what ROX is for. The
single-Pod embedding cache (b) should be `ReadWriteOnce` — exactly one Pod
ever touches it, and if that Pod is rescheduled it should reattach to the
same volume, which is what RWO already guarantees for a single writer. If
swapped: provisioning the shared dataset as RWO would let the first worker
Pod mount it and strand every other worker Pod scheduled onto a different
node in `ContainerCreating`, exactly the scaling failure described in
question 3 — a hard, visible break. Provisioning the serving cache as RWX
wouldn't break anything outright (RWX is a superset of a single-writer
workload's needs), but it would likely mean requesting a more expensive,
network-backed storage tier than a local RWO block disk actually requires
for a workload that never needed multi-node access in the first place — a
quieter cost mistake rather than a scheduling failure.
