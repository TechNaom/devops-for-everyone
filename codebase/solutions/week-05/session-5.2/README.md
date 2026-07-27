# Solution: Fix the Broken Selector

## The bug

`service.yaml`'s `spec.selector` was:

```yaml
selector:
  app: hello-api-web
```

`deployment.yaml`'s Pod template (`spec.template.metadata.labels`) is:

```yaml
labels:
  app: hello-api
```

`hello-api-web` and `hello-api` are two different strings. Kubernetes label selector matching is an exact key/value match, applied to every key listed in the selector — there is no fuzzy matching, no prefix matching, and no warning generated for a "close" mismatch. Because no Pod anywhere in the cluster carries the label `app: hello-api-web`, this Service's Endpoint set is empty, permanently, until the selector or the Pod labels change.

## Why this produces no visible error

This is the part of the bug worth sitting with, because it's what makes this exact mistake so common in real production incidents:

- `kubectl apply -f service.yaml` succeeds. The Service object is valid YAML, every required field is present and well-typed, and Kubernetes has no way to know that `app: hello-api-web` was *supposed* to be `app: hello-api` — from the API server's point of view, a selector matching zero Pods is a completely legal, if unusual, Service.
- `kubectl get svc hello-api-svc` shows the Service as present, with a real `CLUSTER-IP` assigned.
- The only place this bug is visible is `kubectl get endpoints hello-api-svc` (or the newer `kubectl get endpointslices -l kubernetes.io/service-name=hello-api-svc`), which shows `<none>` where you'd expect to see three Pod IPs.
- Anything that tries to actually use the Service sees a connection that fails or hangs — not a clean, immediate error pointing at the real cause.

This is exactly the failure mode called out in the chapter: **a Service with a selector that matches no Pods is created successfully and looks completely normal at a glance.** The only way to catch it is to specifically check Endpoints, or — as in this exercise — read the two label sets side by side and confirm they actually agree.

## The fix

Change `service.yaml`'s selector to match the Pod template's actual label:

```yaml
selector:
  app: hello-api
```

That's the entire fix — one line. After applying it (on a real cluster), `kubectl get endpoints hello-api-svc` would list the three running `hello-api` Pods' IPs and port 8080, and traffic sent to the Service would now correctly load-balance across all three.

## The general lesson

Three separate label fields were in play in this exercise, and only two of them actually needed to agree for the system to work:

| Field | Object | Purpose |
|---|---|---|
| `spec.selector.matchLabels` | Deployment | How the Deployment finds/owns its own Pods |
| `spec.template.metadata.labels` | Deployment | What's physically stamped onto every Pod it creates |
| `spec.selector` | Service | How the Service finds Pods to send traffic to |

The Deployment's own selector already matched its own Pod template correctly (Kubernetes actually validates and rejects a Deployment whose selector doesn't match its own template at creation time — that specific mistake is caught immediately). The bug was entirely in the *Service's* selector failing to agree with that same Pod template label — and a Service has no equivalent built-in validation against "some Deployment somewhere," because a Service is never required to be tied to any specific Deployment at all. It only ever knows about a label, never an object name. That's the trade-off behind the whole design: total decoupling between Service and Deployment, at the cost of no automatic check that the label they're supposed to agree on actually does.
