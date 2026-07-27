# Session 6.2: Storage in Kubernetes

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 6.1 gave you the CNI's answer to "how do Pods talk to each other." This chapter answers the question right behind it: what happens to a Pod's *data* when the Pod itself disappears? Every Pod you've built since Week 5 has been implicitly disposable — the whole point of a Deployment is that Kubernetes can kill a Pod and start a replacement without asking permission, and your application is supposed to not care. That's a wonderful property for a stateless API server. It is a genuinely dangerous property for anything holding data you can't regenerate: a database's files on disk, a vector index built from hours of embedding computation, a partially-trained model checkpoint that took a fleet of GPUs all night to produce.

Kubernetes doesn't solve this by making Pods less disposable — it solves it by separating storage into its own object model that outlives any individual Pod, with a clean division of labor between whoever provisions capacity and whoever consumes it. That's **PersistentVolumes** and **PersistentVolumeClaims**. Layered on top: **StorageClasses**, which make provisioning that capacity automatic instead of a ticket to a platform team, and **StatefulSets**, which give a set of replicas stable identity and stable storage instead of the anonymous, interchangeable identity a Deployment's replicas have. All four of these matter more, not less, once GPUs and model weights are involved — a distributed training job that loses its checkpoint on a Pod restart doesn't get "annoying," it gets "expensive," measured in GPU-hours.

---

## Part 1: Why Pods Are Ephemeral, and Why Storage Can't Be

Go back to what a Pod actually is: a thin wrapper around one or more containers, scheduled onto whichever node has room for it right now, with no promise about which node that is or how long it stays there. A Deployment's entire job is to reconcile "how many replicas should exist" against reality — if a node dies, if a Pod crashes, if you roll out a new image version, the Deployment controller deletes and creates Pods freely to make the actual state match the desired state. None of that machinery asks "but does this Pod have data on it that matters?" By default, the answer is assumed to be no.

And by default, that assumption is *correct* in one crucial sense: anything written to a container's own writable filesystem layer — the layer Docker/containerd adds on top of the read-only image layers — vanishes the instant that container is removed. Not "eventually," not "unless you're careful" — it is gone, immediately, as a direct consequence of how a container's filesystem is constructed. A Pod rescheduled onto a different node doesn't even have the *option* of finding its old data, because that data lived on the original node's local disk and the new Pod is, by definition, running somewhere else.

<div class="what-is">
<span class="label">What is... the actual mechanism that makes container filesystems disposable?</span>
A container image is a stack of read-only layers. When a container starts, the container runtime adds one more layer on top — a writable layer, unique to that specific container instance — and everything the running process writes goes there. Delete the container, and that writable layer is deleted with it; the read-only image layers underneath are untouched (they're shared, immutable, and reused for the next container started from the same image), but whatever the process wrote during its life is gone. This is a deliberate design property, not a bug — it's exactly what makes a container instance safely interchangeable with a fresh one built from the same image.
</div>

So the real question isn't "how do we stop Pods from being ephemeral" — that would undo the entire operational model Kubernetes is built on. The real question is: **for the specific data that does need to survive a Pod's death, restart, or rescheduling onto a different node, how does that data get attached to whichever Pod needs it, wherever that Pod happens to be running?** That's what the rest of this chapter answers.

<div class="real-world-note">
This distinction is exactly why Week 5's Pods, Deployments, and Services worked perfectly well without a single mention of storage — a stateless API server, a request router, most inference-serving front ends: none of them have any data that needs to outlive the Pod. The moment you introduce a database, a vector store, or a training job checkpointing its progress, "just let Kubernetes reschedule me anywhere" stops being free, and you need the object model this chapter covers.
</div>

---

## Part 2: PersistentVolume and PersistentVolumeClaim — The Abstraction

Kubernetes splits storage into two objects with a deliberate separation of concerns, mirroring the same admin/developer split you've already seen with namespaces and resource quotas.

A **PersistentVolume (PV)** is a piece of real storage capacity in the cluster — an actual disk, a network-attached volume, an NFS export, a cloud block-storage volume — represented as a Kubernetes API object. Provisioning a PV is normally a cluster-admin concern: someone (or something) has to actually create the underlying storage and tell Kubernetes about it.

```yaml
apiVersion: v1
kind: PersistentVolume
metadata:
  name: model-checkpoints-pv
spec:
  capacity:
    storage: 100Gi
  accessModes:
    - ReadWriteOnce
  persistentVolumeReclaimPolicy: Retain
  storageClassName: fast-ssd
  nfs:
    server: nfs.internal.example.com
    path: /exports/model-checkpoints
```

A **PersistentVolumeClaim (PVC)** is the developer-facing side: a *request* for storage, made from inside a namespace, that says "I need 100Gi, ReadWriteOnce, ideally on fast SSD" without saying one word about which specific disk, node, or storage backend fulfills it.

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: model-checkpoints-claim
  namespace: training
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd
  resources:
    requests:
      storage: 100Gi
```

Kubernetes's control plane matches PVCs to PVs the same way a matchmaking service works: it looks for a PV whose capacity, access modes, and storage class satisfy the claim, and **binds** them together — a one-to-one relationship for the lifetime of the claim. Once bound, a Pod references the *claim*, never the PV directly:

```yaml
    volumeMounts:
    - name: checkpoint-storage
      mountPath: /checkpoints
  volumes:
  - name: checkpoint-storage
    persistentVolumeClaim:
      claimName: model-checkpoints-claim
```

<div class="what-is">
<span class="label">What is... the point of this two-object indirection instead of just one "volume" object?</span>
The PV/PVC split exists so that a developer writing a Pod spec never has to know or care which physical disk, which cloud provider's block-storage API, or which specific node's local storage actually backs their data — they ask for a *capability* ("100Gi, fast, exclusive access") and the cluster resolves it to a *resource*. This is the same abstraction that a Service provides over a shifting set of Pod IPs, applied to storage: the Pod spec stays stable and portable even as the actual underlying storage implementation changes underneath it, and a cluster admin can swap storage backends, add capacity, or migrate providers without touching a single application manifest.
</div>

If a matching PV is deleted or a Pod is rescheduled onto a different node, the PVC binding is what survives — Kubernetes reattaches the *same* underlying storage to wherever the Pod ends up running (subject to the access mode's constraints, covered in Part 4), which is precisely the property that made this worth building: **the claim, not the Pod, is the durable handle onto the data.**

---

## Part 3: StorageClass and Dynamic Provisioning

Manually pre-creating a PV for every PVC a team might ever request doesn't scale — it puts a cluster admin in the critical path of every new database, every new training job's checkpoint volume, every new PVC anyone writes. **Dynamic provisioning** removes that bottleneck: instead of an admin hand-authoring PV objects ahead of time, a **StorageClass** describes *how* to provision storage on demand, and the cluster automatically creates a matching PV the moment a PVC asks for that class.

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
provisioner: ebs.csi.aws.com
parameters:
  type: gp3
  iops: "6000"
reclaimPolicy: Retain
volumeBindingMode: WaitForFirstConsumer
```

A `provisioner` (a CSI — Container Storage Interface — plugin, almost always, in a modern cluster) is the piece of software that actually knows how to call out to a cloud provider's or storage system's API and create real capacity. When a PVC names a `storageClassName`, the provisioner is invoked automatically, creates the backing volume, and creates and binds the matching PV — no admin ticket, no manual YAML for that PV ever written by a human.

<div class="real-world-note">
<code>volumeBindingMode: WaitForFirstConsumer</code> is worth calling out specifically because it's the setting that keeps dynamic provisioning from silently breaking scheduling. With immediate binding, a volume can get provisioned in an availability zone before Kubernetes has decided which node the consuming Pod will run on — and then the Pod can only be scheduled onto a node in that same zone, sometimes stranding the Pod entirely if no such node has room. <code>WaitForFirstConsumer</code> delays provisioning until a Pod claiming the volume is actually being scheduled, so the provisioner can place the volume in the same zone the scheduler already picked for the Pod, instead of the other way around.
</div>

A cluster typically has several StorageClasses side by side — a `fast-ssd` class for latency-sensitive workloads, a cheaper `standard-hdd` class for archival data, sometimes a `shared-nfs` class for storage that needs to be readable by many Pods at once (Part 4 is about exactly when that matters). A PVC that omits `storageClassName` gets whichever class the cluster marks as its default — worth checking explicitly (`kubectl get storageclass`, looking for the one annotated `(default)`) rather than assuming, since "default" varies by cluster and getting it wrong silently lands a workload on the wrong storage tier.

---

## Part 4: Access Modes — And Why They Matter a Lot More Once GPUs Are Involved

A PV and PVC don't just negotiate capacity — they negotiate **how many Pods, on how many nodes, can mount the volume at once, and whether they can write to it.** This is the **access mode**, and it is the single detail in this chapter most likely to actually break a distributed AI workload if you get it wrong.

- **ReadWriteOnce (RWO)** — the volume can be mounted read-write by a single node at a time. This is the default mental model most people carry from a single-server world: one database, one disk, one writer. Most block-storage volumes (cloud provider EBS-style disks, most SSD-backed storage) are RWO-only by their underlying hardware nature — a block device genuinely can't be safely written by two hosts simultaneously without a clustered filesystem layered on top.
- **ReadOnlyMany (ROX)** — the volume can be mounted read-only by many nodes simultaneously. Nobody writes to it once it's populated; any number of Pods, on any number of nodes, can read from it at the same time.
- **ReadWriteMany (RWX)** — the volume can be mounted read-write by many nodes simultaneously. This requires a storage backend actually built for concurrent multi-writer access — NFS, most cloud "file storage" (as opposed to "block storage") offerings, or a distributed filesystem — not an ordinary block disk.

<div class="what-is">
<span class="label">What is... a concrete failure this actually causes for an AI workload?</span>
A distributed training job spins up ten GPU worker Pods, each needing to read the same 200GB dataset, and someone provisions the dataset volume with a StorageClass backed by ordinary RWO block storage. The first worker Pod schedules fine and mounts it. The second worker Pod, scheduled onto a different node, tries to mount the *same* PVC — and fails, stuck in <code>ContainerCreating</code>, because an RWO volume is only attachable to one node at a time and it's already attached elsewhere. This isn't a Kubernetes bug or a flaky scheduler; it's the access mode doing exactly what it was configured to do. The fix isn't retrying — it's realizing the workload's actual requirement was ReadOnlyMany (many GPU workers, same dataset, nobody writing) and provisioning accordingly.
</div>

That failure mode is exactly why access modes deserve more attention in an AI infrastructure context than they typically get in a general web-services course: a shared training dataset or a shared base-model artifact that multiple GPU worker Pods need to read concurrently is a textbook ReadOnlyMany (or ReadWriteMany, if something also needs to write into that same space, like a shared scratch directory for intermediate results) use case — while a single stateful serving Pod's local inference cache, or a single training job's own checkpoint directory that only *it* writes to, is a textbook ReadWriteOnce case. Picking RWO by habit, because it's the default most tutorials show, for a workload that's actually shared-read-many, is one of the more common and more expensive storage mistakes in a GPU cluster, because the failure doesn't show up in a code review — it shows up at scale-out time, when the second and third replica can't schedule.

### StatefulSets vs. Deployments: identity and storage per replica

Everything so far assumes one Pod per PVC. But some workloads — a distributed vector database, a multi-node training job where each worker needs its *own* private checkpoint volume, anything with per-replica state that other replicas shouldn't share — need each replica to have **its own stable identity and its own stable storage**, not a pool of interchangeable Pods.

A **Deployment**'s replicas are deliberately anonymous and interchangeable: Pod names get a random suffix, any replica can be killed and replaced by an identical one, and there's no concept of "replica #2 specifically." That's exactly right for a stateless API server, and exactly wrong for, say, a 3-node vector database cluster where each node owns its own shard of the index on its own volume, and losing track of "which node is which" would scramble the cluster's own internal replication logic.

A **StatefulSet** gives you three things a Deployment doesn't:

1. **Stable, predictable Pod names** — `vector-db-0`, `vector-db-1`, `vector-db-2`, not random suffixes, and they're created and scaled in that numeric order, one at a time, not all at once.
2. **A stable network identity per replica** — each Pod gets a predictable DNS name via a headless Service, so `vector-db-1` really is reachable at the same address every time it restarts, on whichever node it lands on.
3. **A `volumeClaimTemplate`, not a single shared PVC** — Kubernetes creates one *distinct* PVC per replica, automatically, following the same naming pattern (`data-vector-db-0`, `data-vector-db-1`, ...), and — critically — **if `vector-db-1` is deleted and recreated, it gets reattached to the same `data-vector-db-1` PVC it had before**, not a fresh empty volume and not another replica's data.

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: vector-db
spec:
  serviceName: vector-db
  replicas: 3
  selector:
    matchLabels:
      app: vector-db
  template:
    metadata:
      labels:
        app: vector-db
    spec:
      containers:
      - name: vector-db
        image: registry.example.com/vector-db:2.1.0
        volumeMounts:
        - name: data
          mountPath: /var/lib/vector-db
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 50Gi
```

That last property — a restarted replica finds *its own* previous data, not someone else's and not a blank disk — is the entire reason StatefulSets exist, and it is precisely what a distributed, shardable stateful system (a vector database, a Kafka broker, most databases run natively on Kubernetes) actually needs and a Deployment structurally cannot provide.

---

## Part 5: Worked Example — A Shared Dataset and a Stateful Serving Cache, Side by Side

Put Parts 2 through 4 together against one realistic scenario: an ML platform running two different workloads that need storage for two genuinely different reasons.

**Workload A — a distributed fine-tuning job, four GPU worker Pods, all reading the same 500GB dataset.** Nobody writes to the dataset once it's staged; every worker just streams batches from it. This is the textbook ReadOnlyMany case:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: training-dataset-claim
  namespace: training
spec:
  accessModes:
    - ReadOnlyMany
  storageClassName: shared-nfs
  resources:
    requests:
      storage: 500Gi
```

All four worker Pods' specs reference this exact same `training-dataset-claim` — Kubernetes has no problem attaching one ROX-mode PVC to four Pods on four different nodes simultaneously, because the access mode explicitly allows it, and the underlying `shared-nfs` StorageClass is backed by a provisioner that actually supports concurrent multi-node reads.

**Workload B — a single stateful model-serving Pod, keeping a local on-disk cache of recently-served embeddings to avoid recomputing them.** Exactly one Pod ever reads or writes this cache; if that Pod is rescheduled, it should reattach to the *same* cache, not lose it or share it with a Pod that doesn't exist. This is the textbook ReadWriteOnce case:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: embedding-cache-claim
  namespace: serving
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd
  resources:
    requests:
      storage: 20Gi
```

Notice what would go wrong if these two were swapped: provisioning the 500GB training dataset as ReadWriteOnce would let the first worker Pod mount it and strand the other three in `ContainerCreating` the moment they're scheduled onto different nodes — the exact failure from Part 4's callout box. Provisioning the serving cache as ReadWriteMany wouldn't *break* anything outright (RWX is a superset of what a single-writer workload needs), but it would be requesting capability the workload doesn't use, likely on a more expensive, network-backed storage tier than a local RWO block disk would need to be — a real, if quieter, cost mistake rather than a scheduling failure. Matching the access mode to how many Pods and nodes genuinely need to touch the data — not defaulting to the mode a tutorial happened to show first — is the actual skill this chapter is testing.

---

## Points to Remember

- **A container's own writable filesystem layer is deleted the instant the container is removed** — this is deliberate, not a bug, and it's exactly why anything that needs to survive a Pod's death, restart, or rescheduling needs storage modeled as its own object, separate from the Pod.
- **A PersistentVolume (PV) is real provisioned storage capacity; a PersistentVolumeClaim (PVC) is a developer's request for storage capability** — Kubernetes binds a PVC to a matching PV, and a Pod spec always references the *claim*, never the PV directly, so the underlying storage implementation can change without touching application manifests.
- **A StorageClass makes provisioning automatic (dynamic provisioning)** — a CSI provisioner creates real backing storage and a matching PV the moment a PVC asks for that class, removing a cluster admin from the critical path of every new volume request.
- **Access modes — ReadWriteOnce, ReadOnlyMany, ReadWriteMany — decide how many nodes can mount a volume at once, and whether they can write** — picking RWO by habit for a workload that's actually shared-read-many (a training dataset read by many GPU workers) is a common, expensive mistake that shows up as a stuck `ContainerCreating` Pod at scale-out time, not at code-review time.
- **A StatefulSet gives each replica a stable name, a stable network identity, and its own distinct PVC via a `volumeClaimTemplate`** — a restarted replica reattaches to *its own* previous volume, which is exactly what a distributed vector database, a Kafka-style broker, or any shardable stateful system needs and a Deployment structurally cannot provide.
- **The Core/Pro framing applies here too:** knowing to wire a Pod to a PVC with the right access mode is Core-path fluency; deciding whether a workload needs a Deployment with a shared ROX dataset volume versus a StatefulSet with per-replica RWO storage — and designing the StorageClass tiers a platform actually offers — is the Pro-path, architect-owned extension.

---

## Quick Check: Fill in the Blanks

1. A container's own writable filesystem layer is __________ the instant the container is removed — this is deliberate, not a bug.
2. A PersistentVolumeClaim is a request for storage __________, made without naming which specific disk or backend fulfills it.
3. A __________ makes provisioning automatic, so a CSI provisioner creates real backing storage the moment a PVC asks for it.
4. An access mode that allows many nodes to mount a volume read-only at once, but never write, is called __________ (abbreviation).
5. A __________ gives each replica a stable name, stable network identity, and its own distinct PVC via a `volumeClaimTemplate`.

**Answers:** 1. deleted (or "removed") — 2. capability (or "capacity") — 3. StorageClass — 4. ReadOnlyMany (or "ROX") — 5. StatefulSet

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.2-quiz.md`](../../assessments/quizzes/week-06/session-6.2-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.2-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain the relationship between a PersistentVolume and a PersistentVolumeClaim, and why Kubernetes splits storage into two objects instead of one."*
2. *"A distributed training job's worker Pods are stuck in `ContainerCreating` when scaling past the first replica. Walk me through how you'd diagnose it, and what a storage-related root cause would look like."*
3. *"When would you reach for a StatefulSet instead of a Deployment, specifically because of storage?"*
4. *"What does `volumeBindingMode: WaitForFirstConsumer` actually fix, and what breaks without it?"*
5. *"Design the storage strategy for a platform that needs to serve a large shared, read-only dataset to many GPU training workers, and also run a small stateful vector database — what access modes and object types would you use for each, and why?"*

---

## Core path — guided activity

**Fix the Access-Mode Mismatch.** You'll be given a set of PV, PVC, and Pod manifests for a small multi-worker training setup where the access mode doesn't match how the workload actually uses the volume — find the mismatch using the same reasoning this chapter walked through (how many Pods, on how many nodes, actually need to touch this data, and do any of them write to it), and fix it. Full instructions: [`codebase/exercises/week-06/session-6.2/`](../../codebase/exercises/week-06/session-6.2/).

## Pro path — extended challenge

Design a StatefulSet + per-replica storage template for a small distributed vector-database deployment: three replicas, each needing its own persistent, exclusive volume that survives a Pod restart, plus a stable network identity so the replicas can find each other. Full instructions: [`chapters/session-6-2-storage-in-kubernetes/project/`](../../chapters/session-6-2-storage-in-kubernetes/project/).

## What's next

Session 6.3 — **Autoscaling** — covers HPA, VPA, and the cluster autoscaler, including what changes when the thing being autoscaled is an inference workload rather than a stateless web service; this session's PVCs and StatefulSets are exactly the storage layer that autoscaling logic has to be careful not to break when it scales stateful replicas up and down.
