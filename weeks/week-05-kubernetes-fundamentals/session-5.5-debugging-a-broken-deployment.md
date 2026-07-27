# Session 5.5: Debugging a Broken Deployment

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 5.1 through 5.4 gave you the model (control loops reconciling desired state), the objects (Pods, Deployments, Services), the configuration layer (ConfigMaps and Secrets), and the scheduling layer (resource requests/limits, and how the scheduler places Pods onto nodes). All four of those are things you build. This chapter is the one where something you built doesn't work, and you have to find out why with nothing but a terminal.

That happens constantly, to everyone, at every level of Kubernetes experience — the API surface is large enough, and the number of moving parts between "you write a YAML file" and "your code executes inside a container on some node" is large enough, that a first deployment working perfectly on the first try is closer to luck than to competence. What separates someone who's fluent in Kubernetes from someone who's only read about it isn't that the fluent person's manifests are bug-free. It's that when something breaks, they have a fast, repeatable, deterministic process for finding out exactly why — instead of poking at things at random until something changes.

This chapter is that process: the actual diagnostic toolkit, the failure modes you'll hit most often and what each one really means, the order you should reach for these tools in, and one complete, real debugging session from first symptom to root cause to fix. Everything shown as command output in this chapter is simulated — written to match real `kubectl` behavior exactly, but there's no live cluster behind it. Treat it the way you'd treat a worked example in a textbook: the reasoning is the point, and it transfers directly to a real terminal.

---

## Part 1: The Diagnostic Toolkit

Three commands do almost all of the real work of Kubernetes debugging. They form a chain, each one narrower and deeper than the last, and knowing what question each one actually answers is most of the skill.

### `kubectl get pods` — what's the symptom?

`kubectl get pods` (or `kubectl get pods -n <namespace>` for a specific namespace, or `-o wide` for extra columns like the node and Pod IP) gives you a one-line-per-Pod summary: name, how many of the Pod's containers are ready versus how many exist (`READY`, e.g. `0/1`), a `STATUS` column, a restart count, and age. That `STATUS` column is the single fastest signal in all of Kubernetes, and reading it correctly matters more than any other skill in this chapter:

- **`Running`** — the Pod has been scheduled, its containers have started, and (assuming `READY` shows all containers ready) they're passing their readiness checks. This is the healthy state, but note the parenthetical: a Pod can show `Running` with `READY` at `0/1` — started, but not yet considered healthy. Part 4 of this session's companion project covers exactly that gap.
- **`Pending`** — the Pod object exists in the cluster (it's been written to etcd), but it has not been scheduled onto a node yet, or a node has been assigned but its containers haven't started. Nothing is running. The scheduler is the layer to suspect.
- **`ContainerCreating`** — scheduled, and the kubelet on that node is in the process of starting it (pulling the image, mounting volumes). Normal and transient; only a problem if it never progresses.
- **`ImagePullBackOff`** / **`ErrImagePull`** — the kubelet tried to pull the container image and failed, and after enough consecutive failures, backed off (waiting longer between retries rather than hammering the registry).
- **`CrashLoopBackOff`** — the container started, then exited, and this has happened enough times in a row that the kubelet is now waiting between restart attempts instead of restarting immediately. Critically, this means the container **did** start successfully at the Kubernetes level — the problem is inside the container, not in scheduling or image pulling.
- **`Completed`** — the container ran and exited with status 0 (success). Expected for a one-shot Job; a red flag for anything meant to run continuously.

That status is a symptom, not a diagnosis. It tells you *what category* of problem you have and where to look next — it rarely tells you the actual root cause by itself.

### `kubectl describe pod <name>` — what does Kubernetes say happened?

`kubectl describe pod <name>` gives you the full picture of one Pod: its spec as Kubernetes actually resolved it, its current and last-known container states, and — the part that matters most for debugging — an **Events** section at the bottom. Events are Kubernetes' own audit trail of significant things that happened to this object: `Scheduled`, `Pulling`/`Pulled`, `Created`, `Started`, `BackOff`, `Failed`, `Unhealthy`, `FailedScheduling`, each with a timestamp, a count (if it repeated), and a human-readable message. This is the actual mechanism Kubernetes uses to tell you what went wrong — not a log file you have to go find, but a structured record attached directly to the object that failed.

A `FailedScheduling` event with a message like `0/6 nodes are available: 6 Insufficient memory` is the scheduler telling you, directly, why a Pod is stuck `Pending`. A `Failed` event referencing `rpc error: ... manifest unknown` is the kubelet telling you an image tag doesn't exist in the registry it tried. You should read `describe`'s Events section top to bottom, in order — it's genuinely a timeline, and the last few lines usually tell the most recent and most relevant part of the story.

### `kubectl logs <name>` and `--previous` — what does the application itself say?

`kubectl logs <name>` streams the container's stdout and stderr — exactly what an application would print if you ran it directly in a terminal, nothing more. This is where you find out *why* a container decided to exit, as opposed to *that* it exited (which `describe` already told you). Add `-f` to follow it live, `--tail=50` to limit it, or `-c <container>` if the Pod has more than one container.

The detail that's easy to miss, and genuinely important: **`kubectl logs` without any flag shows the logs of the Pod's current container instance** — the one that's running right now, or the most recent one if the container isn't currently running. If a container has already crashed and restarted, that "current instance" may only be a few seconds old and may not have logged anything useful yet — the fatal error you actually care about was written by the *previous* attempt, and it's gone from the default view the moment a new instance starts. `kubectl logs <name> --previous` explicitly asks for the logs of the immediately preceding, already-terminated container instance instead. Once a Pod is in `CrashLoopBackOff`, `--previous` is very often the only way to see the actual error that caused the crash, rather than a blank or half-started log from the newest attempt.

---

## Part 2: Common Failure Modes, and What Actually Causes Them

### `ImagePullBackOff` / `ErrImagePull`

The kubelet cannot pull the image named in the Pod spec. There are really only a small number of underlying causes, and `describe pod`'s Events section names which one directly:

- **Wrong image name or tag** — a typo, or a tag that was never pushed (`myapp:1.2.4` when only `1.2.3` and `1.2.5` exist). The Events message usually says something like `manifest unknown` or `not found`.
- **Private registry authentication failure** — the registry exists and the tag exists, but the cluster doesn't have (or isn't using) valid credentials to pull from it. This is the direct continuation of Week 4's registry content: a Pod needs an `imagePullSecrets` reference pointing at a Secret holding registry credentials, and a missing or expired one produces an `ErrImagePull` with a message like `unauthorized: authentication required` or `pull access denied`.
- **Registry unreachable** — a network policy, DNS problem, or genuine registry outage. Rarer, but the Events message (a timeout, a DNS resolution failure) usually makes this one distinguishable from the two above.

The fix is almost always in the manifest (correct the image reference) or in the cluster's registry credentials — essentially never in the application code itself, since the container has never even been fetched, let alone started.

### `CrashLoopBackOff`

The container image pulled fine and the container process started — and then exited, repeatedly. This is a strictly different category of problem from `ImagePullBackOff`, because the container genuinely ran; the bug is inside it, or in what it depends on at startup. The most common real causes:

- **A genuine application bug** — an unhandled exception, a failed assertion, code that calls `os.exit(1)` on some startup condition. `kubectl logs --previous` shows this directly, usually as a stack trace or an explicit fatal-error line.
- **A missing or wrong ConfigMap/Secret value the app depends on at startup** — Session 5.3's territory. If the app reads a required environment variable or config value and either doesn't find it or gets an unusable value, many applications are written to fail fast (log a fatal error and exit) rather than run in a broken state. Worth distinguishing from a *different*, Kubernetes-level failure: if a Pod spec references a ConfigMap or Secret **key that doesn't exist at all**, the kubelet can't even build the container's environment, and the Pod shows `CreateContainerConfigError` instead of ever reaching `CrashLoopBackOff` — that's a Kubernetes-level failure to start, not an application-level exit. `CrashLoopBackOff` specifically means the container *did* start with the values it was given; it just didn't like them.
- **A failed liveness probe.** If a container defines a `livenessProbe` and that probe fails repeatedly, the kubelet kills and restarts the container — indistinguishable from an application-level crash unless you check the Pod spec and Events for a probe-related message rather than only the application logs.

### `Pending`

The Pod hasn't been scheduled onto a node at all — nothing is running, so `logs` has nothing to show you, and the entire investigation happens through `describe pod`'s Events section, specifically a `FailedScheduling` event. The message there almost always falls into one of three buckets, directly continuing Session 5.4's scheduling content:

- **Insufficient resources** — every node's allocatable CPU or memory is already committed by other Pods' requests, and no node has room for this Pod's `resources.requests`. The message names the resource and the node count directly (`Insufficient cpu`, `Insufficient memory`).
- **A node selector or affinity rule nothing matches** — the Pod spec requires a label (`nodeSelector`, or a `nodeAffinity` rule) that no node in the cluster actually carries, often because of a typo or a node pool that was decommissioned.
- **Taints with no matching toleration** — a node is marked unschedulable for ordinary Pods (commonly done deliberately for GPU nodes, so only Pods that explicitly tolerate the taint land there), and this Pod doesn't tolerate it.

---

## Part 3: A Systematic Methodology, Not a List of Commands

The three commands in Part 1 aren't interchangeable tools you reach for at random — they form a deliberate sequence, and running them out of order wastes time. This is the same shape as any competent on-call debugging process, applied to Kubernetes specifically:

1. **Start broad — what's the actual symptom?** `kubectl get pods` first, always. It costs nothing, and the `STATUS` column alone often narrows the entire problem down to one of the three categories in Part 2 before you've spent a single second reading logs. Resist the urge to jump straight to `logs` — if the Pod is `Pending`, there are no logs to read yet, and you'll waste time looking for something that doesn't exist.
2. **Narrow down — what does Kubernetes itself say happened?** `kubectl describe pod` next. Its Events section tells you, in Kubernetes' own words, what the control plane and kubelet actually observed — a scheduling failure, an image pull failure, a probe failure, a container exit code. This step alone resolves `ImagePullBackOff` and `Pending` cases completely; you rarely need to go further for those.
3. **Go deep — what does the application itself say?** `kubectl logs` (and `--previous` if it's already restarted) only once you know, from step 2, that the container actually started and the problem is inside it. This is where `CrashLoopBackOff` gets solved — `describe` tells you *that* it crashed and how many times; `logs` tells you *why*.

Skipping straight to step 3 out of habit is one of the most common real mistakes even experienced engineers make under pressure — reading logs for a Pod that's stuck `Pending` and has never run at all is time spent looking in the one place that structurally cannot contain the answer.

---

## A Worked Scenario: Debugging `reco-api`

A team deploys a routine update to `reco-api`, a recommendation service — a new image tag, alongside a small cleanup of its `ConfigMap` that someone did in the same change. The rollout reports success. Two minutes later, an alert fires: error rates on `reco-api` have gone to 100%.

**Step 1 — start broad.**

```
$ kubectl get pods -n reco -l app=reco-api
NAME                        READY   STATUS             RESTARTS      AGE
reco-api-7d8f9c6b45-4kxqp   0/1     CrashLoopBackOff   6 (74s ago)   11m
reco-api-7d8f9c6b45-9wj2l   0/1     CrashLoopBackOff   6 (81s ago)   11m
reco-api-7d8f9c6b45-fzq8t   0/1     CrashLoopBackOff   5 (58s ago)   11m
```

All three replicas, same status. That already rules out a node-specific problem or a single bad instance — this is systemic to the new rollout. `CrashLoopBackOff` means these containers *did* start; per Part 2, that points at an application-level or startup-dependency failure, not a scheduling or image problem.

**Step 2 — narrow down.**

```
$ kubectl describe pod reco-api-7d8f9c6b45-4kxqp -n reco
...
State:          Waiting
  Reason:       CrashLoopBackOff
Last State:     Terminated
  Reason:       Error
  Exit Code:    1
  Started:      Mon, 2026-07-20 14:02:11 +0000
  Finished:     Mon, 2026-07-20 14:02:11 +0000
...
Events:
  Type     Reason     Age                 From     Message
  ----     ------     ----                ----     -------
  Normal   Pulled     11m (x7 over 11m)   kubelet  Container image "ghcr.io/example/reco-api:2.3.1" already present on machine
  Normal   Created    11m (x7 over 11m)   kubelet  Created container reco-api
  Normal   Started    11m (x7 over 11m)   kubelet  Started container reco-api
  Warning  BackOff    38s (x41 over 10m)  kubelet  Back-off restarting failed container reco-api in pod reco-api-7d8f9c6b45-4kxqp
```

Confirmed: the image pulled fine, the container was created and started every time, and it exits with code 1 within the same second it starts. This is not an image problem, and it's not a scheduling problem — it's a fast, immediate application exit, seven times in eleven minutes. Time to go deep.

**Step 3 — go deep.**

```
$ kubectl logs reco-api-7d8f9c6b45-4kxqp -n reco
(no output yet)
```

The current instance is only a few seconds old — it hasn't reached its failure point yet, or already crashed again before the log could be read. This is exactly the situation `--previous` exists for:

```
$ kubectl logs reco-api-7d8f9c6b45-4kxqp -n reco --previous
{"level":"info","msg":"starting reco-api","version":"2.3.1"}
{"level":"info","msg":"loading configuration from environment"}
{"level":"fatal","msg":"failed to connect to redis","error":"dial tcp: lookup redis-cache.prod.svc.cluster.local:6379: no such host"}
```

There's the root cause candidate: the application is trying to resolve `redis-cache.prod.svc.cluster.local:6379` as a **hostname** — but a hostname can't contain a port; that colon-and-port suffix only belongs in a connection string, not in a value meant for DNS resolution. Something handed the app a malformed `REDIS_HOST` value.

**Step 4 — confirm against the actual source, don't guess.**

```
$ kubectl get configmap reco-api-config -n reco -o yaml
data:
  REDIS_HOST: "redis-cache.prod.svc.cluster.local:6379"
  REDIS_PORT: "6379"
```

There it is. The "cleanup" that landed alongside the image bump edited `REDIS_HOST` to include `:6379`, apparently intending to turn it into a single connection string — but the Deployment's container spec still reads `REDIS_HOST` as a bare hostname (it already has a separate `REDIS_PORT`), and the client library dials exactly what it's given. Nobody touched application code, and the image itself is fine; a single ConfigMap edit, made confidently during an unrelated cleanup, broke every replica identically the moment the rollout picked it up.

**The fix, and a detail that matters:**

```
$ kubectl patch configmap reco-api-config -n reco --type merge \
  -p '{"data":{"REDIS_HOST":"redis-cache.prod.svc.cluster.local"}}'
configmap/reco-api-config patched
```

Fixing the ConfigMap alone is **not enough**. A Pod's environment variables are populated once, at container start, from whatever the ConfigMap contained at that moment — updating a ConfigMap does not retroactively push new values into already-running (or already-crash-looping) Pods' environments. The existing Pods need to be replaced so they pick up the corrected value:

```
$ kubectl rollout restart deployment/reco-api -n reco
deployment.apps/reco-api restarted

$ kubectl get pods -n reco -l app=reco-api
NAME                        READY   STATUS    RESTARTS   AGE
reco-api-8f6c7d9b7-2ktqz    1/1     Running   0          45s
reco-api-8f6c7d9b7-6pjmn    1/1     Running   0          41s
reco-api-8f6c7d9b7-lg9wv    1/1     Running   0          38s
```

All three replicas `Running`, `READY 1/1`, zero restarts. Notice how directly the methodology from Part 3 mapped onto this: `get pods` showed a symptom identical across all replicas, ruling out a per-instance fluke; `describe` confirmed the containers genuinely started and ruled out image/scheduling causes; `logs --previous` (not plain `logs`, because the container had already restarted) surfaced the exact error text; and cross-checking that error against the actual ConfigMap — not against the application code — found the real, one-line root cause in under five minutes.

---

## Points to Remember

- **`kubectl get pods` answers "what's the symptom"** — its `STATUS` column (`Pending`, `ImagePullBackOff`, `CrashLoopBackOff`, `Running`, `Completed`) tells you which category of problem you have before you've read a single log line.
- **`kubectl describe pod` answers "what does Kubernetes itself say happened"** — its Events section is the control plane's and kubelet's own structured audit trail (`FailedScheduling`, `Pulled`, `BackOff`, exit codes), and it alone resolves most `Pending` and `ImagePullBackOff` cases completely.
- **`kubectl logs`, and specifically `kubectl logs --previous`, answers "what does the application itself say"** — `--previous` retrieves the immediately preceding, already-terminated container instance's logs, and is very often the only way to see the actual fatal error once a container has already crashed and restarted.
- **`ImagePullBackOff` means the image was never successfully fetched** (wrong name/tag, or a private-registry auth failure); **`CrashLoopBackOff` means the container did start and then exited repeatedly** (an application bug, a bad startup-time config value, or a failing liveness probe); **`Pending` means the scheduler couldn't place the Pod at all** (insufficient resources, or a node-selector/affinity/taint nothing satisfies).
- **The methodology is the actual skill, not the individual commands:** start broad (`get pods`), narrow down (`describe`), then go deep (`logs`) — running these out of order, especially reading logs before confirming the container ever started, wastes real debugging time.
- **The Core/Pro framing applies here too:** running this three-command sequence correctly on a single broken Deployment is Core-path fluency every developer needs; recognizing a Pod that's `Running` and passing every basic check but still receiving zero real traffic because of a subtler, multi-symptom failure (this session's Pro-path project) is the architect-level extension.

---

## Quick Check: Fill in the Blanks

1. A Pod stuck in `CrashLoopBackOff` means the container __________ successfully, but then exited repeatedly — a different category of problem than an image that never pulled.
2. `kubectl describe pod`'s __________ section is Kubernetes' own structured record of what the control plane and kubelet observed happening to that Pod.
3. `kubectl logs <pod> __________` retrieves the logs of the immediately preceding, already-terminated container instance — essential once a container has already restarted at least once.
4. A Pod stuck `Pending` with a `FailedScheduling` event citing `Insufficient memory` means the __________ could not find a node with enough allocatable resources to place it.
5. The systematic debugging order this chapter teaches is: start __________, narrow down with `describe`, then go deep with `logs`.

**Answers:** 1. started — 2. Events — 3. --previous — 4. scheduler — 5. broad

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.5-quiz.md`](../../assessments/quizzes/week-05/session-5.5-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.5-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.5-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Classify the Failure.** You'll be given a set of simulated Pod diagnostic scenarios — fixture data mimicking real `get pods`/`describe`/`logs` output for several different broken deployments — and write a function that classifies each one's failure mode and states the likely fix, using the exact same reasoning this chapter's worked scenario walked through. Full instructions: [`codebase/exercises/week-05/session-5.5/`](../../codebase/exercises/week-05/session-5.5/).

## Pro path — extended challenge

Extend the classifier to handle a genuinely subtler, multi-symptom scenario: a Pod that shows `Running` and `1/1` in `kubectl get pods`, but is actually failing its readiness probe intermittently and never reliably serving traffic through its Service — a failure mode that looks healthy at a glance and requires reading `describe`'s Ready/probe details, not just the top-line status, to catch.

## What's next

Session 5.6 — **Week 5 Lab: Mini Build Day** — deploys a small multi-service application, including one GPU-requesting Pod, to a local cluster, putting every object and diagnostic skill from this week to work end to end.
