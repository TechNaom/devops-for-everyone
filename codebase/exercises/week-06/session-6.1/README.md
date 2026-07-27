# Exercise: Complete a NetworkPolicy Suite for a Model-Serving Namespace

**Session 6.1 — Cluster Networking & the CNI (Core path)**

## The task

This chapter's whole point about NetworkPolicy is that Kubernetes networking
defaults to fully open — every Pod can reach every other Pod, cluster-wide,
until you explicitly say otherwise. You've been handed a namespace layout
where that default has already been narrowed with a `deny-all-ingress`
policy, but the one connection that's actually supposed to work —
`api-gateway` (in the `platform` namespace) calling `model-server` (in the
`ml-serving` namespace) on port `8443` — is currently broken too, because
nothing has explicitly allowed it back in yet.

Your job is to complete the second policy so that, and only that,
connection is allowed through.

## Files

- `namespaces.yaml` — the two namespaces involved (correct, don't edit).
- `model-server-deployment.yaml` — the Pod you're protecting (correct,
  don't edit — but read its labels and port carefully, you'll need them).
- `api-gateway-deployment.yaml` — the one caller that should get through
  (correct, don't edit — same note, read its labels carefully).
- `networkpolicy.yaml` — **this is what you'll complete.** It has two
  policies: `deny-all-ingress` (already correct — establishes the
  default-deny baseline for the whole `ml-serving` namespace) and
  `allow-model-server-from-api-gateway` (has four `___FILL_ME___`
  placeholders for you to replace with the correct values).

## Task 1 — Read the three "given" manifests first

Before touching `networkpolicy.yaml`, answer these for yourself:

- What label does `model-server`'s Pod template actually carry, and what
  port does its container listen on?
- What label does `api-gateway`'s Pod template actually carry?
- What namespace is `api-gateway` actually in, and what label does *that
  namespace itself* carry (check `namespaces.yaml` — namespace labels are
  what a `namespaceSelector` matches against, not the namespace's `name`)?

## Task 2 — Fill in the four placeholders in `networkpolicy.yaml`

Each `___FILL_ME___` has a comment right above it telling you exactly what
belongs there: the label `allow-model-server-from-api-gateway`'s
`podSelector` should match, the namespace label its `namespaceSelector`
should match, the Pod label its inner `podSelector` should match, and the
port its `ports` rule should allow. Get all four right and the rule reads,
in plain English: "allow ingress to `model-server` only from `api-gateway`
Pods, only when those Pods are in a namespace labeled the way `platform`
actually is, only on the port `model-server` actually listens on."

## Task 3 — Validate the YAML you wrote

There's no live cluster in this environment, so validation here means
**syntax and structure**, not a real `kubectl apply`:

```bash
python -c "import yaml; list(yaml.safe_load_all(open('networkpolicy.yaml')))"
```

If that runs with no error, your YAML is syntactically valid — it does
**not** mean your label/namespace/port values are semantically correct.
Task 4 is how you actually check that.

## Task 4 — Trace it by hand

With your filled-in values, trace through: would a Pod labeled
`app: api-gateway`, sitting in the `platform` namespace, actually match
both the `namespaceSelector` and `podSelector` you wrote? Would a
differently-labeled Pod in `platform`, or a Pod labeled `app: api-gateway`
sitting in some *other* namespace, be correctly excluded? If you can't
answer both confidently, revisit your selectors before checking the
solution.

## Debug the reasoning

A teammate suggests simplifying the policy by dropping the
`namespaceSelector` entirely and only matching on
`podSelector: {matchLabels: {app: api-gateway}}`, reasoning that "the label
is specific enough, nobody else would use that name." Using this chapter's
Part 4 argument, explain concretely what could go wrong with that
simplification in a cluster shared by multiple teams — and why a
namespace, not a label, is the actual trust boundary a NetworkPolicy should
lean on.

## A note on tooling for this exercise

These manifests are designed to be **reviewed and validated for syntax and
structure**, not applied against a live cluster as part of this write-up —
there is no live cluster provisioned for this exercise environment, exactly
like Week 5's manifest-based exercises. If you do have access to a local
cluster (`kind`, `minikube`, `k3d`) with a NetworkPolicy-capable CNI
installed (the default `kind` cluster's CNI does **not** enforce
NetworkPolicy out of the box — you'd need to install Calico or Cilium on it
first, which is itself a nice way to see Part 3's point made concrete),
you're encouraged to actually apply these and test the connection with
`kubectl exec ... -- curl`.

## Checking your work

There's no automated grader for this exercise. Fill in all four
placeholders, run the `yaml.safe_load_all` check above to confirm valid
syntax, complete Task 4's trace-by-hand, then compare your completed file
against
[`../../../solutions/week-06/session-6.1/networkpolicy.yaml`](../../../solutions/week-06/session-6.1/networkpolicy.yaml)
and its accompanying `README.md` for the full reasoning.
