# Project Scenario: The Deployment That Looks Fine

`payments-api` runs as a 3-replica Deployment behind a `ClusterIP` Service,
`payments-api-svc`. A teammate pings you: "checkout is timing out talking to
payments-api, but the dashboard shows it's up." You open a terminal.

## First glance — and why it's misleading

```
$ kubectl get pods -n payments -l app=payments-api
NAME                            READY   STATUS    RESTARTS   AGE
payments-api-6b9d7f5c8-2kxqp    0/1     Running   0          22m
payments-api-6b9d7f5c8-8vwmn    0/1     Running   0          22m
payments-api-6b9d7f5c8-qz4lt    0/1     Running   0          22m
```

Every single replica says `STATUS: Running`. If you only glance at that
column — which is exactly what most dashboards surface, and exactly what a
tired on-call engineer does at 3 a.m. — this Deployment looks completely
healthy. It is not. Look one column to the left: `READY` is `0/1` on all
three. `Running` only means the container process is alive; it says nothing
about whether that container is actually able to serve traffic. That's a
distinct concept, called **readiness**, and it's the entire subject of this
project.

## What `describe pod` actually shows

```
$ kubectl describe pod payments-api-6b9d7f5c8-2kxqp -n payments
...
Conditions:
  Type              Status
  Initialized       True
  Ready             False
  ContainersReady   False
  PodScheduled      True
...
Events:
  Type     Reason     Age                 From     Message
  ----     ------     ----                ----     -------
  Normal   Started    22m                 kubelet  Started container payments-api
  Warning  Unhealthy  2m (x38 over 21m)   kubelet  Readiness probe failed: HTTP probe failed with statuscode: 503
```

The container started 22 minutes ago and has never crashed — `RESTARTS` is
`0`, and there is no `BackOff` event anywhere. This is not `CrashLoopBackOff`
from the Core exercise; the process is genuinely alive the entire time. But
its `readinessProbe` (an HTTP check the kubelet runs against the container
on a schedule, separate from any `livenessProbe`) has been failing with a
`503` for at least the last 21 minutes, repeated 38 times. A `Pod` that
fails its readiness probe is deliberately **not** counted as an `Endpoint`
for any Service selecting it — this is Kubernetes working exactly as
designed, not a bug: it exists specifically so that Services stop routing
traffic to instances that report they aren't ready to handle it.

## Why the Service side looks empty, not broken

```
$ kubectl get endpoints payments-api-svc -n payments
NAME                ENDPOINTS   AGE
payments-api-svc     <none>     4h12m
```

The Service's `selector` matches these Pods' labels correctly — this isn't
Session 5.2's "selector typo" bug. The Service is doing exactly what it's
supposed to: it only ever forwards traffic to Pods that are both selected
*and* currently `Ready`. Right now, zero Pods satisfy both conditions, so
`payments-api-svc` has zero Endpoints — any connection to it fails or hangs,
identically to a genuine selector mismatch, but for a completely different
underlying reason.

## The actual root cause

`payments-api`'s readiness probe hits `GET /healthz`, and that handler
checks a downstream dependency (a feature-flag service) as part of deciding
whether to report itself ready. That dependency was redeployed an hour ago
with a new, stricter timeout, and `payments-api`'s health check now exceeds
it just often enough to flap between ready and not-ready — never crashing,
never restarting, just quietly failing its own health contract while
`kubectl get pods` keeps saying `Running` the entire time.

## Your task

Write a diagnostic function that looks at **both** the Pod-level evidence
(status, ready conditions, `Unhealthy` events) **and** the Service-level
evidence (selector, Endpoints) together, and produces a diagnosis that
correctly distinguishes this failure mode — call it `not_ready` — from every
failure mode the Core exercise already covers (`image_pull_failure`,
`crash_loop`, `pending_scheduling`), and explicitly states *why* `Running`
alone was not enough evidence to call this Pod healthy.

Open `diagnose_service_health.py` and fill in the `TODO`s. Compare against
`solution.py` once you've made a genuine attempt — it includes the full
written reasoning, not just the finished function.
