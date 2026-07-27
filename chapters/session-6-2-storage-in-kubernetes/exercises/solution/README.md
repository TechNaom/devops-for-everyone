# Solution: Fix the Access-Mode Mismatch

## The bug

In `deployment.yaml` (the exercise's original, unchanged here),
`training-worker` runs 4 replicas, each mounting `training-dataset-claim`
read-only, with no indication any of them writes to it:

```yaml
spec:
  replicas: 4
  ...
        volumeMounts:
        - name: dataset
          mountPath: /data/training-set
          readOnly: true
```

But the exercise's `pvc.yaml` provisioned that claim as:

```yaml
spec:
  accessModes:
    - ReadWriteOnce      # <-- wrong: this only allows one node to mount it at a time
```

`ReadWriteOnce` allows the volume to be mounted read-write by exactly one
node at a time. It does not matter that the Deployment mounts it
`readOnly: true` at the container level — the *access mode* on the PVC
itself is what Kubernetes enforces when deciding whether a second node is
allowed to attach the volume at all, and RWO says no.

## What you'd see on a live cluster

```
$ kubectl get pods -l app=training-worker -o wide
NAME                                READY   STATUS              RESTARTS   AGE   NODE
training-worker-6c9f8d7b5-a1b2c     1/1     Running             0          20s   node-1
training-worker-6c9f8d7b5-d3e4f     0/1     ContainerCreating   0          20s   node-2
training-worker-6c9f8d7b5-g5h6i     0/1     ContainerCreating   0          20s   node-3
training-worker-6c9f8d7b5-j7k8l     0/1     ContainerCreating   0          20s   node-4

$ kubectl describe pod training-worker-6c9f8d7b5-d3e4f
...
Events:
  Type     Reason              Age   From                     Message
  ----     ------              ----  ----                     -------
  Warning  FailedAttachVolume  18s   attachdetach-controller  Multi-Attach error for volume "pvc-..." Volume is already used by pod(s) training-worker-6c9f8d7b5-a1b2c
```

That `Multi-Attach error` line is the exact diagnosis: the volume behind
`training-dataset-claim` is already attached, read-write, to node-1 (where
the first Pod landed), and its `ReadWriteOnce` access mode forbids
attaching it anywhere else at the same time — regardless of the fact that
every consuming Pod only mounts it read-only at the container level. Access
mode is enforced at the volume-attach layer, before the container-level
`readOnly: true` flag is even relevant.

## The fix

Change `pvc.yaml`'s `accessModes` from `ReadWriteOnce` to `ReadOnlyMany` —
see `pvc.yaml` in this solutions folder for the corrected file. No change
is needed to `storageclass.yaml` or `deployment.yaml`; both were correct as
given (the `shared-nfs` StorageClass's NFS-based provisioner genuinely
supports concurrent multi-node mounts, and the Deployment already mounts
the volume read-only at the container level — the bug was entirely in the
PVC's declared access mode).

After the fix, re-applying would show all four replicas reaching
`Running`, each on a different node, all mounting the same underlying
volume concurrently:

```
$ kubectl get pods -l app=training-worker -o wide
NAME                                READY   STATUS    RESTARTS   AGE   NODE
training-worker-<new-hash>-aaaaa    1/1     Running   0          25s   node-1
training-worker-<new-hash>-bbbbb    1/1     Running   0          25s   node-2
training-worker-<new-hash>-ccccc    1/1     Running   0          25s   node-3
training-worker-<new-hash>-ddddd    1/1     Running   0          25s   node-4
```

## Task 5 — reasoning answer

Yes — switching to `ReadWriteMany` would also have fixed the scheduling
failure, since RWX permits concurrent multi-node mounts just like ROX does.
But `ReadOnlyMany` is still the better choice here, because it encodes the
workload's actual contract, not just a mode that happens to make the error
disappear: nothing in this Deployment ever writes to the dataset, and
`ReadOnlyMany` makes that guarantee enforceable at the platform level — if
a future code change (or a bug) tried to open that mount path for writing,
it would fail immediately and loudly, rather than silently succeeding and
potentially corrupting a dataset that other training runs also depend on
being byte-for-byte stable. Choosing the *narrowest* access mode that
actually satisfies the workload, rather than the first one that clears the
scheduling error, is the same least-privilege instinct this program has
applied to RBAC and Linux permissions elsewhere — it's not just about
getting Pods to `Running`, it's about the access mode itself acting as a
guardrail against a whole class of future mistakes.

## Verifying these manifests

These manifests were checked for syntactic and semantic correctness by
careful review against the Kubernetes API schema (valid `apiVersion`/`kind`
combinations, correct field nesting for `volumeClaimTemplates`,
`persistentVolumeClaim.claimName`, and `accessModes`), and every YAML file
was parsed with `python -c "import yaml; yaml.safe_load(open(...))"` to
confirm it's syntactically valid — they were not applied against a live
cluster as part of producing this solution. The included
`validate_storage.py` was run directly against both the buggy and fixed
PVC/Deployment pairs to confirm it correctly flags the mismatch and clears
once fixed. If you have access to a local cluster with an NFS-capable CSI
driver, applying these yourself is the best way to confirm the live-cluster
behavior described above.
