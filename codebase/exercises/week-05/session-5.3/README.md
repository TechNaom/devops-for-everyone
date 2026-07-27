# Exercise: Fix the Miswired Secret

`invoice-api` needs a non-sensitive log level and feature flag (from a
ConfigMap) and a sensitive database password (from a Secret), wired into one
Deployment. Someone wrote all three manifests, but the Pod won't start
cleanly. Your job: find the exact mismatch using the same diagnostic process
this session's lesson walked through — `kubectl describe pod`, then compare
the Secret's actual keys against what the Deployment references — and fix
it.

**A note on tooling for this exercise:** these manifests are designed to be
**reviewed and reasoned about**, not run against a live cluster as part of
this write-up — there is no live cluster provisioned for this exercise
environment. If you do have access to a local cluster (`kind`, `minikube`,
`k3d`), you're encouraged to actually `kubectl apply -f` these files and
watch the real failure happen; the steps below describe exactly what you'd
see if you do.

## Files

- `configmap.yaml` — the ConfigMap (correct, don't edit)
- `secret.yaml` — the Secret (correct, don't edit)
- `deployment.yaml` — the Deployment (buggy — this is what you'll fix)

## Task 1 — Read all three manifests before touching anything

Look at `secret.yaml`. What key(s) does its `data` map actually define?

Look at `deployment.yaml`. What key does the `secretKeyRef` under `env`
actually ask for?

Write down, in your own words, what you'd expect to happen when this
Deployment is applied.

## Task 2 — Apply and observe (if you have a cluster) or trace by hand

If you have a cluster:

```sh
kubectl apply -f configmap.yaml
kubectl apply -f secret.yaml
kubectl apply -f deployment.yaml
kubectl get pods -l app=invoice-api
```

You should see a Pod stuck — not `Running`. Then:

```sh
kubectl describe pod <pod-name>
```

Read the **Events** section at the bottom. It names exactly which key,
in which Secret, it expected but couldn't find.

If you don't have a cluster, trace it by hand: compare `secret.yaml`'s
`data` map key-by-key against `deployment.yaml`'s `secretKeyRef.key`. The
mismatch is the same thing `kubectl describe pod` would have told you.

## Task 3 — Confirm the root cause directly

```sh
kubectl get secret invoice-api-db-secret -o yaml
grep -A3 "secretKeyRef" deployment.yaml
```

Compare what these two show you side by side — that comparison is the
entire bug.

## Task 4 — Fix it

Edit `deployment.yaml` so the `key:` field under `secretKeyRef` matches a
key that actually exists in `invoice-api-db-secret`. Re-apply (or, if
tracing by hand, re-check your corrected file against `secret.yaml`) and
confirm the Pod would now be expected to reach `Running`.

## Task 5 — Debug the reasoning

Before you compared the Secret's keys against the Deployment's
`secretKeyRef`, would decoding the Secret's base64 value
(`echo "c3VwZXJzZWNyZXRwYXNzMTIz" | base64 -d`) have told you anything
useful about *this specific bug*? Explain why or why not — and contrast
that with what the lesson's Part 3 said base64 decoding *does* reveal (the
plaintext credential itself, trivially). What does that difference tell you
about what a Secret's encoding does and doesn't protect against?

## Checking your work

Compare your fixed `deployment.yaml` and your Task 5 answer against
[`../../../solutions/week-05/session-5.3/README.md`](../../../solutions/week-05/session-5.3/README.md),
once you've made a genuine attempt.
