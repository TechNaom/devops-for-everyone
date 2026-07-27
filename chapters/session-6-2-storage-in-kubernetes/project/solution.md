# Solution: A Small Distributed Vector Database

## The filled-in manifests

```yaml
apiVersion: v1
kind: Service
metadata:
  name: vecdb
  namespace: vectordb
  labels:
    app: vecdb
spec:
  clusterIP: None      # <-- makes this a headless Service
  selector:
    app: vecdb
  ports:
  - name: grpc
    port: 7000
    targetPort: 7000
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: vecdb
  namespace: vectordb
spec:
  serviceName: vecdb    # <-- names the headless Service above
  replicas: 3
  selector:
    matchLabels:
      app: vecdb
  template:
    metadata:
      labels:
        app: vecdb
    spec:
      containers:
      - name: vecdb
        image: registry.example.com/vecdb:1.0.0
        ports:
        - name: grpc
          containerPort: 7000
        volumeMounts:
        - name: data
          mountPath: /var/lib/vecdb
        env:
        - name: VECDB_REPLICA_NAME
          valueFrom:
            fieldRef:
              fieldPath: metadata.name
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

Full copies of both objects are also included in this folder as
[`statefulset.yaml`](statefulset.yaml) and [`service.yaml`](service.yaml).

## Question 1 — which field satisfies which requirement

No single field gives you all four hard requirements from `scenario.md` —
they come from four distinct pieces working together:

| Requirement | Field responsible |
|---|---|
| Own persistent, exclusive volume per replica, reattached on restart | `volumeClaimTemplates` — generates one distinct PVC per replica (`data-vecdb-0`, `data-vecdb-1`, `data-vecdb-2`), and a recreated replica reattaches to its own previously-bound PVC by the matching name, not a fresh one. |
| Stable, individually-addressable network identity | `clusterIP: None` on the Service (making it headless) + `serviceName: vecdb` on the StatefulSet — together these give every replica a predictable DNS record (`vecdb-0.vecdb.vectordb.svc.cluster.local`, etc.), resolvable individually, not load-balanced across replicas the way a normal ClusterIP Service would. |
| Replicas come up in order on fresh bring-up | This is a StatefulSet's *default* Pod management behavior (`podManagementPolicy: OrderedReady`, which you get automatically unless you explicitly override it to `Parallel`) — `vecdb-0` must reach `Running` and `Ready` before `vecdb-1` is even created, and so on. |
| Exclusive, single-writer access per volume | `accessModes: ["ReadWriteOnce"]` in the `volumeClaimTemplates` spec — since exactly one Pod (the specific replica that owns that PVC) ever mounts each individual volume, RWO is not just sufficient, it's the correct, narrowest mode. |

## Question 2 — why ReadWriteOnce here, but ReadOnlyMany in the Core exercise

This is the single most important distinction the whole session is testing,
applied to a second scenario: **the correct access mode depends on how many
distinct Pods actually touch the *same* volume, not on how many replicas the
workload has in total.**

- The Core exercise's `training-dataset-claim` is **one PVC, referenced by
  all four worker replicas simultaneously** — four different Pods, on four
  different nodes, all needing concurrent access to the exact same
  underlying volume. That's a textbook `ReadOnlyMany` case (nobody writes to
  it).
- `vecdb`'s `volumeClaimTemplates` produces **three separate PVCs, one per
  replica** — `data-vecdb-0` is mounted by `vecdb-0` and only `vecdb-0`,
  ever. No other replica ever touches that specific volume. Each individual
  volume has exactly one writer for its entire lifetime, which is exactly
  what `ReadWriteOnce` is for.

Both are correct uses of the access-mode system — they just answer a
different question (`ReadOnlyMany` because *many Pods share one volume*;
`ReadWriteOnce` because *each Pod has its own volume, exclusively*), and
mixing them up in either direction breaks the workload: giving `vecdb` a
single shared `ReadWriteMany` volume instead of per-replica PVCs would mean
all three replicas write into the same disk with no isolation between
shards, corrupting the exact per-shard ownership model `vecdb` depends on.

## Question 3 — what happens on scale-down and scale-back-up

This is the StatefulSet gotcha this project specifically wants you to
verify: **scaling a StatefulSet down does *not* delete the scaled-down
replica's PVC.** If you scale `vecdb` from 3 replicas to 2, `vecdb-2` is
deleted, but `data-vecdb-2` — its PVC — is left behind, still bound, still
holding whatever shard data `vecdb-2` had written. Scaling back up to 3
recreates `vecdb-2` and reattaches it to that same `data-vecdb-2` PVC,
picking up exactly where it left off, not a blank volume.

This is deliberate, not an oversight: destroying a replica's data the
instant you scale down would make temporary scale-downs (a maintenance
window, a cost-saving off-hours scale-in) catastrophically lossy for a
stateful, shardable system. But it also means **StatefulSet PVCs are not
automatically garbage-collected** the way a Deployment's Pods are — if you
permanently decommission a replica (not a temporary scale-down, an actual
"this shard is retired"), its PVC and the storage behind it keep costing
money and sitting around until someone explicitly runs
`kubectl delete pvc data-vecdb-2` themselves. (Kubernetes 1.27+ adds an
optional `persistentVolumeClaimRetentionPolicy` field on the StatefulSet
spec that can change this default — `whenScaled: Delete` instead of the
default `Retain` — worth knowing exists, even though this project's
manifests leave it at the safer default.)

## Question 4 — what breaks if this were "simplified" into a Deployment with one shared PVC

Concretely, three of the four hard requirements break:

- **Own persistent, exclusive volume per replica** breaks outright: a
  Deployment's Pod template can only reference one hardcoded `claimName` in
  its `volumes:` block, so all three replicas would mount the *same* PVC —
  there is no per-replica templating mechanism in a Deployment at all. If
  that shared PVC were `ReadWriteOnce` (the natural choice for fast block
  storage), the second and third replicas would fail to schedule exactly
  like the Core exercise's training workers did. If it were `ReadWriteMany`
  instead so all three *could* mount it, all three replicas would now be
  reading and writing the *same* directory with no isolation — corrupting
  whichever shard-ownership metadata `vecdb` keeps on disk, since the whole
  point of per-replica shards is that they don't share a filesystem.
- **Reattaching to your own previous volume on restart** breaks: a
  Deployment's replicas are anonymous — there's no "replica #2 specifically"
  concept, no stable name, so there's no way to guarantee a recreated Pod
  gets any particular PVC even if you tried to fake per-replica PVCs by hand.
- **Stable, individually-addressable network identity** breaks: a
  Deployment's Pods get random name suffixes and are fronted by an ordinary
  load-balancing Service by default — an admin tool or a peer replica trying
  to reach "the Pod that owns shard 2 specifically" has no stable address to
  target.

Only "replicas come up in order" is even theoretically salvageable with a
Deployment (and only clumsily, via manual `readinessProbe` gating and a lot
of hoping) — the other three requirements are structural properties a
Deployment's object model cannot express at all, which is exactly why this
project asked you to reach for a StatefulSet in the first place.

## Verifying these manifests

Every YAML file in this project was parsed with
`python -c "import yaml; yaml.safe_load(open(...))"` to confirm syntactic
validity, and reviewed field-by-field against the Kubernetes API schema for
`Service`, `StatefulSet`, and `volumeClaimTemplates` (correct nesting,
correct `apiVersion`/`kind` pairs, valid `accessModes` values). They were not
applied against a live cluster as part of producing this solution — there is
no live cluster provisioned for this project environment. If you have access
to a local multi-node cluster, applying these yourself and actually running
the scale-down/scale-up experiment from Question 3 is the best way to
confirm the PVC-retention behavior described above firsthand.
