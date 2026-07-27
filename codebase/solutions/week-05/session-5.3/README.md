# Solution: Fix the Miswired Secret

## The bug

In `configmap.yaml` and `secret.yaml` (the exercise's originals, unchanged
here), the Secret `invoice-api-db-secret` defines exactly one key under
`data`:

```yaml
data:
  DB_PASSWORD: c3VwZXJzZWNyZXRwYXNzMTIz
```

But the exercise's `deployment.yaml` referenced it as:

```yaml
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: invoice-api-db-secret
              key: DB_PASS      # <-- does not exist in the Secret's data map
```

`DB_PASS` and `DB_PASSWORD` are different strings — Kubernetes does no
fuzzy matching on Secret/ConfigMap keys, so this is a hard failure, not a
silently-wrong value.

## What you'd see on a live cluster

```
$ kubectl get pods -l app=invoice-api
NAME                           READY   STATUS                 RESTARTS   AGE
invoice-api-7d8f9c6b5d-x2k9p   0/1     CreateContainerConfigError   0     12s

$ kubectl describe pod invoice-api-7d8f9c6b5d-x2k9p
...
Events:
  Type     Reason     Age   From               Message
  ----     ------     ----  ----               -------
  Normal   Scheduled  15s   default-scheduler   Successfully assigned default/invoice-api-... to node-1
  Normal   Pulled     14s   kubelet             Container image "registry.example.com/invoice-api:1.4.2" already present on machine
  Warning  Failed     13s   kubelet             Error: couldn't find key DB_PASS in Secret default/invoice-api-db-secret
```

That `Events` line is the entire diagnosis, stated almost word-for-word:
the kubelet tried to resolve `secretKeyRef` at container-creation time,
looked for a key named `DB_PASS` inside `invoice-api-db-secret`, and it
isn't there — only `DB_PASSWORD` is. The container is never even started;
this fails before the application ever runs, which is why there's no
application log to check, only the kubelet's own error.

## The fix

Change `deployment.yaml`'s `secretKeyRef.key` from `DB_PASS` to
`DB_PASSWORD`, matching what the Secret actually defines (see
`deployment.yaml` in this solutions folder for the corrected file). No
change is needed to `configmap.yaml` or `secret.yaml` — both were correct
as given; the bug was entirely on the consuming side.

After the fix, re-applying would show:

```
$ kubectl get pods -l app=invoice-api
NAME                           READY   STATUS    RESTARTS   AGE
invoice-api-<new-hash>-abcde   1/1     Running   0          20s
```

## Task 5 — reasoning answer

Decoding the Secret's base64 value
(`echo "c3VwZXJzZWNyZXRwYXNzMTIz" | base64 -d` → `supersecretpass123`)
tells you nothing about *this* bug — the bug isn't about the value being
wrong or unreadable, it's about the **key name** the Deployment asks for
not existing at all. Base64-decoding a Secret's value is only relevant when
you're checking whether the *value itself* is correct (e.g., "is this
really the password we think it is") — a completely different failure mode
than "the reference to this Secret is spelled wrong."

That contrast is exactly the point the lesson's Part 3 makes about what a
Secret's encoding does and doesn't protect against: base64 makes the stored
value trivially recoverable to anyone who can read the object at all (which
is the whole "not real security" argument), but it has zero bearing on
whether the *Pod spec's reference* to a given key is correctly wired up —
that's a plain naming/schema problem, solved by comparing two YAML files
side by side, not by decoding anything.

## Verifying these manifests

These manifests were checked for syntactic and semantic correctness by
careful review against the Kubernetes API schema (valid `apiVersion`/`kind`
combinations, correct field nesting for `envFrom`/`secretKeyRef`, a `data`
map matching what each is referenced by) — they were not applied against a
live cluster as part of producing this solution. If you have access to a
local cluster (`kind`, `minikube`, `k3d`), applying them yourself is the
best way to confirm the behavior described above.
