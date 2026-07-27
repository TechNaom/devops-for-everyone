# Solution: Fix the Broken Selector

## The bug

`service.yaml`'s `spec.selector` was `app: hello-api-web`. `deployment.yaml`'s
Pod template (`spec.template.metadata.labels`) is `app: hello-api`. Those are
two different strings. Kubernetes label matching is an exact key/value match
applied to every key in the selector &mdash; no fuzzy matching, no prefix
matching, no warning for a "close" mismatch. Because no Pod anywhere carries
the label `app: hello-api-web`, this Service's Endpoint set is empty,
permanently, until one side or the other changes.

## Why it produces no visible error

- `kubectl apply -f service.yaml` succeeds &mdash; the YAML is valid and every
  field is well-typed. Kubernetes has no way to know `hello-api-web` was
  supposed to be `hello-api`; a selector matching zero Pods is a completely
  legal Service.
- `kubectl get svc hello-api-svc` shows it present, with a real `CLUSTER-IP`.
- The only place this is visible is `kubectl get endpoints hello-api-svc`
  (or `kubectl get endpointslices -l kubernetes.io/service-name=hello-api-svc`),
  which shows `<none>` where you'd expect three Pod IPs.
- Anything that tries to use the Service sees a connection that fails or
  hangs, not a clean error pointing at the real cause.

## The fix

Change the selector to `app: hello-api` &mdash; see `solution/service.yaml`.
That one-line fix is the entire diagnosis and repair; once applied on a real
cluster, `kubectl get endpoints hello-api-svc` would list all three running
Pods' IPs and port 8080.

## The general lesson

Three label fields were in play, and only two needed to agree: the
Deployment's own `spec.selector.matchLabels` versus its own
`spec.template.metadata.labels` (Kubernetes validates this pair itself, at
creation time, and rejects a mismatch outright) &mdash; and separately, the
Service's `spec.selector` versus that same Pod template label, which has
**no** equivalent built-in validation, because a Service is never required
to be tied to any specific Deployment. It only ever knows a label, never an
object name. Total decoupling between Service and Deployment is the whole
point of the design &mdash; and the cost of that decoupling is that nothing
automatically checks the label they're supposed to agree on actually does.
