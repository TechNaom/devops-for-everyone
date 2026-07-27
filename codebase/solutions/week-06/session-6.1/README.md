# Solution: Complete a NetworkPolicy Suite for a Model-Serving Namespace

## The four values, and where each one comes from

| Placeholder | Value | Where it comes from |
|---|---|---|
| Outer `podSelector.matchLabels.app` | `model-server` | `model-server-deployment.yaml`'s Pod template label — this is *who the policy protects*. |
| `namespaceSelector.matchLabels.team` | `platform` | `namespaces.yaml`'s `platform` namespace's own `labels.team` — **not** the namespace's `metadata.name`. A `namespaceSelector` matches namespace *labels*, never the namespace name directly. |
| Inner `podSelector.matchLabels.app` | `api-gateway` | `api-gateway-deployment.yaml`'s Pod template label — this is *who's allowed to call in*, scoped to Pods inside whichever namespace matched the `namespaceSelector` above. |
| `ports[0].port` | `8443` | `model-server-deployment.yaml`'s `containerPort` — the rule should allow exactly the port the Pod actually listens on, nothing broader. |

## Why both selectors have to be present together

The `from` entry combines a `namespaceSelector` *and* a `podSelector` inside
the same list item. That combination is deliberate and important: when both
appear together under one `from` entry, Kubernetes requires **both to
match** — the caller must be in a namespace matching `team: platform` *and*
be a Pod matching `app: api-gateway`. If they were written as two *separate*
list items instead (`from: [{namespaceSelector: ...}, {podSelector: ...}]`),
Kubernetes would treat them as an **OR** — any Pod in the `platform`
namespace *or* any Pod anywhere labeled `app: api-gateway` — which is a much
broader, likely unintended allowance. Getting this nesting right (one
`from` entry, both selectors inside it) is the single most common mistake
in NetworkPolicy authoring, and it's worth double-checking every time.

## Debug the reasoning — model answer

Dropping the `namespaceSelector` and matching only on
`podSelector: {matchLabels: {app: api-gateway}}` checks the Pod's label
only, cluster-wide — it doesn't check which namespace that Pod is actually
in at all. In a cluster shared by multiple teams (exactly the scenario
Session 6.5 builds toward), nothing stops a different team's namespace from
containing a Pod that also happens to carry the label `app: api-gateway` —
whether by coincidence, by a copy-pasted manifest, or by a compromised Pod
deliberately relabeling itself to try to slip through exactly this kind of
policy. A label is just metadata the Pod's own spec sets; a namespace is a
genuine boundary the platform team controls independently of what any
individual team labels their own Pods. That's why the fix always pairs a
`podSelector` with a `namespaceSelector`: it's checking the label the
*trusted* dimension (which namespace, controlled by platform operators) and
using it to bound what the *untrusted* dimension (arbitrary Pod labels,
controlled by whichever team owns that namespace) is allowed to mean.

## Verifying this manifest

This file was checked for syntactic and semantic correctness by careful
review against the Kubernetes NetworkPolicy API schema (valid
`apiVersion`/`kind`, correct nesting of `namespaceSelector`/`podSelector`
inside a single `from` entry, label values matching what
`namespaces.yaml`/`model-server-deployment.yaml`/`api-gateway-deployment.yaml`
actually define) and with:

```bash
python -c "import yaml; list(yaml.safe_load_all(open('networkpolicy.yaml')))"
```

which confirms it parses as valid YAML. It was **not** applied against a
live cluster as part of producing this solution — there is no cluster
provisioned in this environment. If you have access to a local cluster
with a NetworkPolicy-capable CNI (Calico or Cilium — the default `kind` CNI
does not enforce NetworkPolicy at all), applying this and testing the
connection directly is the best way to confirm the behavior described here.
