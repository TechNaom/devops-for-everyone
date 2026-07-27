# Exercise: Fix the Access-Mode Mismatch

`training-worker` is a 4-replica GPU training Deployment where every worker
Pod needs to read the same 500Gi shared dataset — nobody writes to it once
it's staged. Someone provisioned the `PersistentVolumeClaim` backing that
dataset, but got the access mode wrong. Your job: find the mismatch using
the same reasoning this session's lesson walked through — how many Pods, on
how many nodes, actually need to touch this data, and does any of them
write to it? — and fix it.

**A note on tooling for this exercise:** these manifests are designed to be
**reviewed and reasoned about**, not run against a live cluster as part of
this write-up — there is no live cluster provisioned for this exercise
environment. If you do have access to a local cluster (`kind`, `minikube`,
`k3d` with an NFS-capable CSI driver), you're encouraged to actually
`kubectl apply -f` these files and watch the real failure happen; the steps
below describe exactly what you'd see if you do. A small Python script,
`validate_storage.py`, is included so you can check your reasoning
mechanically even without a cluster — it doesn't touch a cluster either,
it just reads the YAML files and cross-checks access mode against replica
count the same way you're asked to by hand.

## Files

- `storageclass.yaml` — the StorageClass (correct, don't edit)
- `pvc.yaml` — the PersistentVolumeClaim (buggy — this is what you'll fix)
- `deployment.yaml` — the 4-replica training Deployment (correct, don't edit)
- `validate_storage.py` — a review script that cross-checks a PVC's access
  mode against a workload's replica count; run it before and after your fix

## Task 1 — Read all three manifests before touching anything

Look at `deployment.yaml`. How many replicas does `training-worker` run?
Does the Pod template mount `training-dataset-claim` as read-only or
read-write?

Look at `pvc.yaml`. What access mode does it request?

Write down, in your own words, what you'd expect to happen when four
replicas of this Deployment try to schedule across four different nodes,
all referencing the same PVC.

## Task 2 — Apply and observe (if you have a cluster) or trace by hand

If you have a cluster:

```sh
kubectl apply -f storageclass.yaml
kubectl apply -f pvc.yaml
kubectl apply -f deployment.yaml
kubectl get pods -l app=training-worker -o wide
```

You should see one Pod `Running` and the other three stuck in
`ContainerCreating`, each scheduled onto a different node. Then:

```sh
kubectl describe pod <one-of-the-stuck-pods>
```

Read the **Events** section. It names the volume-attach failure directly —
the PVC is already mounted read-write on a different node.

If you don't have a cluster, trace it by hand (or run the validator):

```sh
python validate_storage.py pvc.yaml deployment.yaml
```

## Task 3 — Confirm the root cause directly

```sh
grep -A2 "accessModes" pvc.yaml
grep -B2 -A3 "replicas" deployment.yaml
```

Compare what these two show you side by side — a single-node-only access
mode against a workload that runs more than one replica, with no guarantee
those replicas land on the same node. That comparison is the entire bug.

## Task 4 — Fix it

Edit `pvc.yaml` so its `accessModes` reflects how the workload actually uses
the volume: every replica only reads from it, and any number of them may do
so concurrently, on any number of nodes. Re-run the validator to confirm:

```sh
python validate_storage.py pvc.yaml deployment.yaml
```

## Task 5 — Debug the reasoning

Would switching the access mode to `ReadWriteMany` instead of `ReadOnlyMany`
also have fixed the scheduling failure in Task 2? Explain why or why not —
and then explain why `ReadOnlyMany` is still the *better* choice for this
specific workload even though `ReadWriteMany` would technically also work.
What does that difference tell you about matching an access mode to what a
workload actually needs, versus just to what makes the error go away?

## Checking your work

Compare your fixed `pvc.yaml` and your Task 5 answer against
[`../../../solutions/week-06/session-6.2/README.md`](../../../solutions/week-06/session-6.2/README.md),
once you've made a genuine attempt.
