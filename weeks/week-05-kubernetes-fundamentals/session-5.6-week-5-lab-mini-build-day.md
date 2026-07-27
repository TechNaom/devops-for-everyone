# Session 5.6: Week 5 Lab — Mini Build Day

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, you've built a real, mechanical mental model of Kubernetes: why it exists at all as a control loop reconciling desired state against reality rather than a script that runs once (Session 5.1), what a Pod, a Deployment, and a Service actually are and how label selectors are the one thread tying all three together (Session 5.2), how configuration is supposed to stay out of your container image entirely, injected at deploy time through ConfigMaps and Secrets instead of baked in (Session 5.3), how the scheduler actually decides where a Pod lands once you tell it what resources — including a GPU — that Pod needs (Session 5.4), and how to read the specific, mundane signals Kubernetes gives you when a deployment is broken instead of guessing (Session 5.5). Today, none of that is new information. Today is about proving to yourself that it connects, by designing and writing one coherent manifest set for a small multi-service application — the kind of thing a real platform team actually reviews and applies, not five disconnected YAML files that each happen to be individually correct.

This is the same instinct Session 3.6 built at the end of Week 3 and Session 4.6 built at the end of Week 4, aimed at a new layer of the stack. There, the discipline was "a fast check gates a slower one, nothing merges unless both are green," and then "a security check gates a registry push, nothing ships unless it passes." Here, the discipline is the same shape, one level higher: every object in this build depends on getting a handful of small, specific things right — a label that has to match character-for-character, a resource number that has to appear in two places and agree, a key name that has to be spelled identically in two different files — and Kubernetes will not warn you if you get any one of them wrong. It will simply accept your YAML, report success, and quietly not do what you asked. If you can already explain why a Service with a mismatched selector produces zero errors and zero Endpoints (Session 5.2), or why a Pod with no resource requests gets the weakest QoS guarantee by default (Session 5.4), you already have everything you need for today's build — today is where those separate facts become one system you can hold in your head at once.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is a small, real multi-service application: a **`frontend`** service and a **`gpu-worker`** service, sharing configuration, running in their own namespace, deployed with every object type Week 5 covered.

**The shape, end to end:**

- **A `mini-build-day` namespace.** Not strictly required — every object here could live in `default` — but a real platform team almost never leaves application objects sitting in the default namespace, and naming this one gives every other manifest somewhere deliberate to point.
- **One `ConfigMap` (`app-config`), shared by both services.** Non-sensitive settings — a log level, a model name, a request timeout — read by both `frontend` and `gpu-worker` via `envFrom`, so both containers see the exact same values without either one hardcoding anything. This is Session 5.3's core argument made literal: the same configuration object serving two completely different Deployments, because configuration is a deploy-time concern, not a per-service, per-image one.
- **One `Secret` (`app-secrets`), also shared.** A single sensitive value — an inference API key — read by both services the same way. As Session 5.3 stressed hard enough to be worth repeating here: this Secret is base64-*encoded*, not encrypted. Using a Secret instead of a ConfigMap for this value is still the right call — it keeps the value out of a plain-text `env:` block a reviewer might skim past, and gives a platform team exactly one kind of object to apply RBAC restrictions against — but nothing about the object itself is cryptographic protection.
- **A `frontend` Deployment (2 replicas) and its Service.** The public-facing half of the app. Its Pod template's labels are what its own Service's selector has to match, character-for-character — Session 5.2's whole Part 3 in miniature.
- **A `gpu-worker` Deployment (1 replica) and its Service.** The simulated inference half — a container that explicitly requests `nvidia.com/gpu: 1` under both `resources.requests` and `resources.limits`, alongside ordinary `cpu`/`memory` requests and limits, exactly the way Session 5.4 described GPU scheduling actually working: an extended resource that the scheduler either can fully satisfy on some node with a GPU device plugin, or can't schedule at all — there's no partial, compressible middle ground the way there is with CPU.

Every container in this build carries explicit resource requests and limits — no exceptions, including the GPU worker's ordinary CPU and memory footprint alongside its GPU request. That's a deliberate, load-bearing choice, not decoration: Session 5.4 spent real time on what happens by default when a container has none (QoS class `BestEffort`, the first Pods reclaimed under node pressure), and this build's whole "done well vs. done technically" contrast in Part 3 depends on that fact being fresh.

<div class="diagram">
System shape

Namespace: mini-build-day
│
├── ConfigMap: app-config          (LOG_LEVEL, MODEL_NAME, REQUEST_TIMEOUT_MS)
├── Secret:    app-secrets          (INFERENCE_API_KEY)
│
├── Deployment: frontend (x2)  ──►  Service: frontend-svc     (ClusterIP)
│     labels: app=frontend            selector: app=frontend
│     resources: requests+limits      ports: 80 -> 8080
│     envFrom: app-config
│     env:     app-secrets
│
└── Deployment: gpu-worker (x1)  ──►  Service: gpu-worker-svc  (ClusterIP)
      labels: app=gpu-worker             selector: app=gpu-worker
      resources: requests+limits         ports: 80 -> 9090
        cpu/memory AND nvidia.com/gpu: 1
        (requests == limits for the GPU)
      envFrom: app-config
      env:     app-secrets
</div>

Notice what this deliberately is, and isn't. It isn't a real inference workload — `gpu-worker`'s image is a stand-in, the same honest-stub spirit as Session 4.6's Flask service. It *is* a real, complete, reviewable set of Kubernetes API objects: every field that would matter to a real cluster is present and has to be correct, and the two most common, quietest ways to get this specific shape wrong — a label selector that looks right but doesn't match, and a container nobody remembered to give resource limits — are exactly what Part 3 walks through.

---

## Part 2: The Build, Step by Step

**Step 1 — Decide the namespace, once, and use it everywhere.** `mini-build-day` isn't required by Kubernetes, but every object below carries `metadata.namespace: mini-build-day` so the whole app lives together, separable from anything else that might exist in the same cluster. In real practice, this is usually the very first design decision a platform team makes for any new service — not because a single-namespace app breaks without it, but because "which namespace does this belong to" is a much harder question to answer correctly after fifty services have already landed in `default`.

**Step 2 — Write the ConfigMap first, before either Deployment.** Both Deployments are about to reference `app-config` by name, so it needs to exist (conceptually, in your manifest set — order doesn't matter to `kubectl apply -f .` applying a whole directory, but it matters to *you* designing this coherently) before you write the containers that consume it.

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: mini-build-day
data:
  LOG_LEVEL: "info"
  MODEL_NAME: "mini-sentiment-v1"
  REQUEST_TIMEOUT_MS: "3000"
```

**Step 3 — Write the Secret next, and say out loud what it is and isn't.** `app-secrets` holds `INFERENCE_API_KEY`, base64-encoded — a reversible encoding, not a cipher, exactly as Session 5.3 covered. `echo "<the value>" | base64 -d` recovers the plaintext instantly, no key required. Using a Secret object here is still correct practice; just don't let "I used a Secret" become "I encrypted this," because those are two different claims.

**Step 4 — Write the `frontend` Deployment, and get the label story straight before anything else.** Three label-shaped fields matter, and Session 5.2 named exactly why: `spec.selector.matchLabels` (how the Deployment finds its own Pods), `spec.template.metadata.labels` (what actually gets stamped onto every Pod it creates), and — critically, since it lives on a different object entirely — the Service's own `spec.selector`, which you haven't written yet but which absolutely must agree with the second of these three, later. Both containers (`frontend` and `gpu-worker`, in Step 6) pull configuration the same way:

```yaml
      envFrom:
        - configMapRef:
            name: app-config
      env:
        - name: INFERENCE_API_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: INFERENCE_API_KEY
```

And every container gets an explicit `resources` block — this is Session 5.4's rule, applied without exception:

```yaml
      resources:
        requests:
          cpu: "100m"
          memory: "128Mi"
        limits:
          cpu: "250m"
          memory: "256Mi"
```

**Step 5 — Write the `frontend` Service, and match its selector against the Deployment's Pod template labels, not against the Deployment's own name or its `spec.selector`.** This is the exact spot Session 5.2 flagged as the quiet, common mistake: it's tempting to think a Service "selects a Deployment," but a Service has no concept of a Deployment at all — it only ever selects Pods, by label, and the only labels that matter are the ones physically stamped onto each Pod by `spec.template.metadata.labels`.

```yaml
apiVersion: v1
kind: Service
metadata:
  name: frontend-svc
  namespace: mini-build-day
spec:
  type: ClusterIP
  selector:
    app: frontend
  ports:
    - port: 80
      targetPort: 8080
```

**Step 6 — Write the `gpu-worker` Deployment, with the GPU request in both places.** Everything from Step 4 applies again — the same `envFrom`/`env` wiring, the same non-negotiable `resources` block — plus one addition: `nvidia.com/gpu: "1"`, under both `requests` and `limits`, with the identical value in each.

```yaml
      resources:
        requests:
          cpu: "500m"
          memory: "1Gi"
          nvidia.com/gpu: "1"
        limits:
          cpu: "1"
          memory: "2Gi"
          nvidia.com/gpu: "1"
```

Why both, and why equal? A GPU is not a compressible resource the way CPU is — a container can't "borrow" 30% of a spare GPU cycle the way it can briefly burst above its CPU request. Kubernetes' extended-resource model reflects that: request and limit for `nvidia.com/gpu` must agree, because there's no meaningful in-between state to allow for.

**Step 7 — Write the `gpu-worker` Service, with the same selector discipline as Step 5.** `selector: app: gpu-worker`, matching `gpu-worker`'s Pod template labels exactly — no new idea here, just the same rule applied a second time, which is precisely the point: once you can do this correctly once, doing it correctly for every Service in a real cluster is the same mechanical check, repeated.

**Step 8 — Validate the whole manifest set before trusting it.** With no live cluster required, a small validation script can catch both of this build's classic failure modes offline: does every Service's selector actually match some Deployment's Pod template labels, and does every container actually have both `resources.requests` and `resources.limits` set? That script — `validate_manifests.py` — is part of this session's exercise, and it's worth internalizing what it can and can't do: it can catch exactly the two silent, no-error mistakes above; it cannot replace `kubectl apply --dry-run=server` against a real API server, which would additionally catch things like a CRD that doesn't exist or an RBAC rule that would reject the object outright.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write every object this build needs — the right kinds, the right names, nothing missing — and still ship something that would fail the first real request routed at it, with `kubectl apply` reporting success the whole time.

**Done technically (passes, but misses the point):** Every object exists. `kubectl apply -f .` reports every object created. `kubectl get deployments -n mini-build-day` shows `frontend` at `2/2` and `gpu-worker` at `1/1`. And yet: `frontend-svc`'s selector reads `app: frontend-web`, while the `frontend` Deployment's Pod template stamps `app: frontend` — a difference of exactly one suffix, introduced by someone renaming a label on one file and forgetting the other. The Service creates successfully, gets a ClusterIP, and has **zero Endpoints** — nothing anywhere in `kubectl apply`'s output says so. Separately, the `frontend` container was written with no `resources` block at all, because "it's just a small service, it'll be fine" — which means those Pods run with QoS class `BestEffort`, the first class of Pods the kubelet evicts the moment this node comes under real memory pressure, a fact that will surface exactly once, during an incident, months from now.

**Done well (the actual goal):** Every label selector is checked against the Pod template labels it's supposed to match, not assumed correct because the file "looks right" — the same mechanical comparison Session 5.2's worked scenario walked through, applied as a discipline rather than a one-time exercise. Every single container, including the GPU worker's ordinary CPU/memory footprint alongside its GPU request, carries explicit `resources.requests` and `resources.limits` — so every Pod in this build has a deliberate, known QoS class, not whatever the scheduler defaults to when nobody said otherwise. And the whole manifest set gets run through something like `validate_manifests.py` before anyone calls it done — not because that script replaces reading the YAML carefully, but because a mechanical, repeatable check catches exactly the two mistakes above every single time, instead of depending on whoever's reviewing it that day happening to notice a one-character label difference.

The gap between these two versions isn't more objects — the same six Kubernetes objects exist either way, in files that are individually valid YAML and would both pass `kubectl apply` without a single error. It's whether the *relationships between* those objects — a selector matching a template, a resource request matching a resource limit for an extended resource, a container actually declaring what it needs — were verified mechanically, or assumed correct because nothing crashed. That's the same lesson Weeks 3 and 4 kept teaching in different clothes: the parts existing is not the bar. The parts being correctly wired together, and something actually checking that they are, is.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 5's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, exactly which two fields on exactly which two objects have to match character-for-character for a Service to have any Endpoints at all — not "the Service and the Deployment need to match," but the precise field names? If that's fuzzy, Session 5.2's worked scenario in Part 3 is worth a second pass.
- When you wrote (or read) the `resources` block on `gpu-worker`'s container, did the reason `nvidia.com/gpu` needs to appear identically under both `requests` and `limits` feel concrete — "oh, that's *why*, GPUs aren't compressible the way CPU is" — or did it still feel like an arbitrary rule you're copying because the example did it that way?
- If someone handed you a Deployment and Service pair right now and asked "is this actually going to work," could you answer that from reading the YAML alone, the way this session's exercise asks you to — or would you need to actually apply it to a cluster and check `kubectl get endpoints` to know?

This isn't busywork. Week 6 builds directly on top of the assumption that you can already read a Service's selector and a Deployment's Pod template and know, immediately, whether they agree — because networking between services gets meaningfully more complex from here, and every later session assumes this specific piece of reasoning is no longer something you have to think hard about.

---

## Points to Remember

- **A Service selects Pods by label, never by Deployment name** — the only labels that matter are the ones physically stamped on by `spec.template.metadata.labels`, and a selector that doesn't match produces a Service with zero Endpoints, silently, with no error anywhere.
- **Every container should carry explicit `resources.requests` and `resources.limits`, without exception** — a container with neither gets QoS class `BestEffort` by default, the first class of Pods reclaimed under node memory pressure, and that's true whether or not the container also requests a GPU.
- **An extended resource like `nvidia.com/gpu` must have identical values under `requests` and `limits`** — GPUs aren't a compressible resource the way CPU is, so there's no meaningful in-between state for Kubernetes to allow.
- **A shared ConfigMap and Secret are a normal, correct pattern across multiple services**, not a special case — configuration and credentials are a deploy-time concern that doesn't care how many Deployments happen to read the same values.
- **This build reuses every earlier session's rules as one connected system, not five separate facts.** The control-loop model explains why any of this self-heals at all; Pods/Deployments/Services explain what you're wiring together; ConfigMaps/Secrets explain what you're injecting; resource requests/limits and GPU scheduling explain what you're asking the scheduler for; and the debugging instincts from 5.5 are exactly what you reach for the moment any one piece of this quietly doesn't work.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.6-quiz.md`](../../assessments/quizzes/week-05/session-5.6-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.6-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Design, at a high level, a Kubernetes manifest set for a small multi-service app with one GPU-requesting component. What objects do you need, and what's the one relationship between two of them that's most likely to silently break?"*
2. *"A Service exists, has a ClusterIP, and `kubectl apply` reported no errors — but nothing can reach it. Walk me through your diagnostic process."*
3. *"Why does Kubernetes require a GPU request and a GPU limit to be equal, when it doesn't require that for CPU?"*
4. *"Two completely different Deployments both read from the same ConfigMap and the same Secret. Is that good design or a red flag — what would make you decide?"*
5. *"A teammate says a Kubernetes manifest set is 'done' because every object applies without an error. What would you check before agreeing?"*

The full Week 5 written exam, covering all six sessions, is in [`assessments/written-exams/week-05-exam.md`](../../assessments/written-exams/week-05-exam.md).

---

## Core path — guided activity

Build the full manifest set described in Part 1 — the namespace, the shared ConfigMap and Secret, and the `frontend`/`gpu-worker` Deployment+Service pairs — then find and fix the two intentional bugs shipped in this session's exercise (a label-selector mismatch and a missing resource block), and confirm the included `validate_manifests.py` script passes every check once both are fixed. Full starter structure: [`codebase/exercises/week-05/session-5.6/`](../../codebase/exercises/week-05/session-5.6/).

## Pro path — extended challenge

Extend `validate_manifests.py` with one additional, genuinely useful check of your own design — for instance, flagging a container image tag of `latest` (Week 4's tagging discipline, applied to a Kubernetes manifest instead of a registry push), or flagging a single-replica Deployment for a component this build's own labels mark as user-facing. Then write a short paragraph, from an architect's seat, on which of this script's checks you'd actually want wired into a real CI pipeline as a merge-blocking gate before any of these manifests reach a cluster, versus which stay advisory-only — the same required-vs-informational line Sessions 1.6, 3.6, and 4.6 have each raised, now applied one layer higher, at the manifest set itself.

## What's next

**Week 5's written exam** covers all six sessions — the control-loop model, the Pod/Deployment/Service triangle, ConfigMaps and Secrets, resource scheduling and GPUs, debugging a broken deployment, and this session's synthesis build. Week 6 picks up immediately after with the networking layer underneath everything a Service does — the `ClusterIP`/`NodePort`/`LoadBalancer` distinction Session 5.2 introduced gets a full, mechanical treatment, building directly on the assumption that reading a Service's selector against a Deployment's Pod template is no longer something you have to think hard about.
