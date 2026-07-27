# Exercise: Fix the Broken Selector

**Session 5.2 — Pods, Deployments & Services**

## Setup

This exercise ships two manifests:

- `deployment.yaml` — a Deployment running 3 replicas of `hello-api`. This file is **correct** — don't edit its labels.
- `service.yaml` — a Service meant to load-balance traffic across those 3 Pods. This file has a **real bug**.

> **A note on how to check your work:** there is no live cluster wired up for this exercise (see the program-wide note on Kubernetes exercises — manifests here are designed to be reasoned about and reviewed, not run against a real cluster as part of grading). If you *do* have access to a cluster (`kind`, `minikube`, a cloud sandbox), you're encouraged to actually `kubectl apply -f` both files and confirm your diagnosis with `kubectl get endpoints` — that's the best possible way to build real intuition for this bug. But the exercise is fully completable by reading the YAML alone.

## Your task

1. Read both manifests carefully. Do not run anything yet.
2. Identify every label involved:
   - The label(s) in `deployment.yaml`'s `spec.selector.matchLabels` (how the Deployment finds its own Pods).
   - The label(s) in `deployment.yaml`'s `spec.template.metadata.labels` (what's actually stamped onto each Pod the Deployment creates).
   - The label(s) in `service.yaml`'s `spec.selector` (how the Service decides which Pods to send traffic to).
3. Write down, in your own words, which two of those three label sets actually need to match each other for the Service to work, and confirm whether they do.
4. If you have cluster access, apply both files and run `kubectl get endpoints hello-api-svc` (or `kubectl get endpointslices -l kubernetes.io/service-name=hello-api-svc`). Predict what you'll see *before* running it.
5. Fix `service.yaml` so it actually selects the Deployment's Pods, and re-check.

## Hints (open only if stuck)

<details>
<summary>Hint 1</summary>
The Deployment's own `spec.selector.matchLabels` and the Service's `spec.selector` are two <em>separate</em> fields on two separate objects. They don't have to match each other directly — but both of them need to match what's actually written in <code>spec.template.metadata.labels</code>, because that's the only place labels get physically stamped onto a real, running Pod.
</details>

<details>
<summary>Hint 2</summary>
Compare the exact string values character by character: <code>app: hello-api</code> versus <code>app: hello-api-web</code>. Kubernetes label matching is an exact key/value match — there is no partial-match, prefix-match, or "close enough" behavior.
</details>

<details>
<summary>Hint 3</summary>
A Service with a selector that matches zero Pods is not an error state. It creates successfully, gets a ClusterIP, and simply has no Endpoints. Nothing in <code>kubectl apply</code> output or <code>kubectl get svc</code> will flag this for you — you have to check <code>kubectl get endpoints</code> (or read the YAML) specifically.
</details>

## Checking your work

Compare your fixed `service.yaml` against [`codebase/solutions/week-05/session-5.2/`](../../../solutions/week-05/session-5.2/), once you've made a genuine attempt. The solution's `README.md` explains the fix in full, including exactly why this class of bug produces no error message anywhere.
