# Solution: Two Versions, One Service

## The completed Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: checkout-api-svc
spec:
  selector:
    app: checkout-api
  ports:
    - port: 80
      targetPort: 8080
      protocol: TCP
  type: ClusterIP
```

## Why the selector uses `app: checkout-api` and nothing else

Both `checkout-api-v1` and `checkout-api-v2`'s Pod templates carry **two** labels: a shared one (`app: checkout-api`) and a version-specific one (`version: v1` or `version: v2`). A Service's selector is a set of key/value pairs that must **all** be present on a Pod for it to match — adding `version: v1` to the selector would immediately exclude every `v2` Pod, collapsing this back into a single-version setup and defeating the entire point of the project. By selecting on only the label the two Deployments have in common, every Pod from both Deployments — 9 from `v1`, 1 from `v2`, 10 total — becomes a matching Endpoint of the same Service, and the version-specific label becomes purely informational: still visible in `kubectl get pods --show-labels`, but invisible to the Service's routing decision.

This is the same mechanism from Part 3 of the chapter, just deliberately applied across two Deployments instead of one: a Service never knows or cares which Deployment a Pod came from. It only ever evaluates labels.

## What the 9:1 replica ratio actually does

A Service load-balances roughly evenly across whichever Endpoints currently match its selector, with no awareness that some of those Pods happen to belong to a different Deployment or image version. With 9 `v1` Pods and 1 `v2` Pod behind the same selector, roughly 1 request in 10 (about 10%) lands on `v2` — but that ratio is a **side effect of replica counts**, not a deliberately engineered traffic percentage. It's a genuinely blunt instrument compared to what Week 8's real canary/progressive-delivery tooling does:

- It can only move in increments of "one whole Pod out of the total," so with 10 total Pods you get steps of roughly 10% each — you cannot cleanly dial in 1% or 2% this way without running an impractically large total replica count.
- It ties traffic percentage directly to *compute cost* — getting `v2` down to a genuinely small slice of traffic means running very few `v2` replicas, which also means very little redundancy for those replicas if one of them has a bad moment.
- It has no concept of gradually shifting the ratio over time, automated rollback on an error-rate threshold, or session affinity — a real canary controller (Week 8) manipulates traffic weighting directly, independent of how many replicas of each version happen to be running, and can automate the promote/rollback decision based on live metrics.

This project's label scheme is the right *mechanical* foundation for all of that — Week 8's tooling still relies on exactly this kind of shared/distinct label split — but the replica-ratio trick itself is a stopgap, not the real thing.

## Targeting only `v2` for a debugging session

To route requests to *only* the `v2` Pods temporarily, the Service's selector would need to change (or a second, temporary Service would need to be created) to include the version-specific label:

```yaml
selector:
  app: checkout-api
  version: v2
```

This is exactly why keeping the version label on every Pod, even though the main Service ignores it, matters: it's what makes a second, narrowly-scoped Service (or a temporary edit to this one) possible without touching the Deployments at all. Note that editing the *existing* `checkout-api-svc` this way would send **100%** of its traffic to the single `v2` Pod, not just an internal debugging slice — in a real scenario you'd almost always create a separate, temporary Service (e.g., `checkout-api-v2-debug`) with this narrower selector instead, so you don't interrupt the live 9:1 split that real traffic is depending on.
