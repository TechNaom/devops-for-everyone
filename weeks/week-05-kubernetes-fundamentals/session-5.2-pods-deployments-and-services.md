# Session 5.2: Pods, Deployments & Services

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 5.1 established the idea underneath everything Kubernetes does: you declare a desired state, and a control loop continuously watches the real world and pushes it toward that state — reconciliation, not a one-time script. That's the right mental model, but it's abstract until you can point at the actual objects a control loop is reconciling. This chapter makes it concrete: the three objects you will write, read, and debug more than any other in Kubernetes — the **Pod**, the **Deployment**, and the **Service** — with their real API fields, not a simplified paraphrase of them.

By the end of this chapter you should be able to look at a Deployment and Service manifest and trace, mechanically, exactly how a request from outside the cluster ends up executing inside one specific container, and why that path survives a Pod being killed and replaced without anyone noticing.

---

## Part 1: Pods — the actual smallest deployable unit

The single most common misconception coming into Kubernetes is that it schedules containers. It doesn't. It schedules **Pods**.

A Pod is a thin wrapper around one or more containers that are guaranteed to be scheduled onto the same node, share a network namespace (so they see each other on `localhost` and share one IP address), and can share storage volumes. That's the entire definition — nothing more. Kubernetes never places a bare container on a node; the Pod is the atomic unit the scheduler reasons about, the unit that gets an IP address, and the unit whose lifecycle (Pending, Running, Succeeded, Failed) the control plane tracks.

**Why not schedule containers directly?** Because a huge fraction of real workloads are actually *groups* of tightly coupled processes that need to be co-located and treated as a single scheduling and networking unit — and rather than build a second, separate grouping concept, Kubernetes made the group itself the primitive. A single container is simply the common case of a group with one member, not a special case bolted on afterward.

In the overwhelming majority of real deployments, a Pod does contain exactly one container — your application, and nothing else. This chapter and the rest of Week 5 default to that shape. But it's worth an honest, brief note on when a second container earns its place in the same Pod: the **sidecar** pattern, where a helper container runs alongside your application to do something that's genuinely tied to that one Pod's lifecycle — shipping logs off to a collector, terminating TLS, or refreshing a credential onto a shared volume the main container reads from. The sidecar shares the Pod's network and volumes specifically *because* it needs to act on that one Pod's traffic or filesystem, not the whole node's. That pattern deserves its own deep treatment later in this program; for now, the only thing to take away is that "one container per Pod" is the default you should reach for, and a second container is a deliberate, justified exception, not a place to casually stuff unrelated processes.

Here's a minimal, complete Pod manifest:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hello-api-standalone
  labels:
    app: hello-api
spec:
  containers:
    - name: hello-api
      image: ghcr.io/example/hello-api:1.0
      ports:
        - containerPort: 8080
```

Note the `labels` field under `metadata` — a simple key/value map attached to the object. It looks like decoration. It is not. Part 3 of this chapter is entirely about why that map is the single most load-bearing field in this whole session.

**A crucial, easy-to-miss fact:** you will almost never write a bare Pod manifest like the one above in real work, and that's deliberate — it's the subject of Part 2.

---

## Part 2: Deployments — why you don't manage Pods directly

If you create the Pod above directly and it crashes, or the node it's on dies, nothing brings it back. A bare Pod has no supervisor above it reconciling its existence — Session 5.1's control loop needs *something* to own that job, and a Pod does not own itself.

That something is a **ReplicaSet**, and above the ReplicaSet, the object you actually write, is a **Deployment**. The relationship is a strict, three-level chain:

```
Deployment  --manages-->  ReplicaSet  --manages-->  Pods
```

A **ReplicaSet**'s entire job is to guarantee that a specified number of Pods matching a label selector are running at all times — Session 5.1's reconciliation loop, applied specifically to "keep N replicas alive." If a Pod dies, the ReplicaSet's controller notices the actual state has drifted from the desired count and creates a replacement. That's self-healing, and it's real, but a ReplicaSet by itself has a serious gap: it has no built-in concept of *rolling out a new version*. If you edit a ReplicaSet's Pod template to point at a new image tag, existing Pods don't update — the new template only applies to Pods created *after* the change.

A **Deployment** sits one layer above the ReplicaSet specifically to close that gap. It manages ReplicaSets the same way a ReplicaSet manages Pods, and it adds the two things that make it the object you actually use in practice:

1. **Declarative, controlled rollouts.** Change the image tag in a Deployment's Pod template, and the Deployment controller creates a *new* ReplicaSet with the updated template, then incrementally scales the new ReplicaSet up and the old one down (the default `RollingUpdate` strategy), rather than you hand-managing two ReplicaSets yourself.
2. **Self-healing as a package deal.** Because a Deployment owns a ReplicaSet, and a ReplicaSet owns reconciling Pod count, you get 5.1's control-loop guarantee "for free" the moment you create a Deployment — you never interact with the ReplicaSet directly, but it's there, doing exactly the job described above.

This is why the guidance is so consistent in real practice: **you almost never create a bare Pod or a bare ReplicaSet.** You create a Deployment, and Kubernetes creates and owns the ReplicaSet and Pods underneath it for you. Here's the same `hello-api` application as a Deployment:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hello-api
  labels:
    app: hello-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: hello-api
  template:
    metadata:
      labels:
        app: hello-api
    spec:
      containers:
        - name: hello-api
          image: ghcr.io/example/hello-api:1.0
          ports:
            - containerPort: 8080
```

Three fields deserve a close look, because a mistake in any of them is one of the most common real bugs in Kubernetes manifests:

- `spec.replicas` — the desired count. The Deployment (via its ReplicaSet) reconciles the actual running count toward this number continuously.
- `spec.selector.matchLabels` — how the Deployment (and the ReplicaSet it creates) identifies *which* Pods belong to it. This must match the labels on the Pod template below it — Kubernetes actually validates this at creation time and rejects a Deployment whose selector doesn't match its own template.
- `spec.template.metadata.labels` — the labels stamped onto every Pod this Deployment creates. This is the *same* `app: hello-api` label that Part 1 flagged as load-bearing — it's about to become the connective tissue to a Service.

Run `kubectl set image deployment/hello-api hello-api=ghcr.io/example/hello-api:1.1` and the Deployment controller does the entire rollout described above, without you touching a ReplicaSet or a Pod by hand — declarative updates and self-healing, delivered as one coherent object.

---

## Part 3: Services — the stable address problem, solved by label selectors

Pods are, by design, disposable and ephemeral. A Deployment replacing a crashed Pod, a rolling update swapping old Pods for new ones, or the scheduler simply moving a Pod to a different node after an eviction — all of these routinely destroy a Pod and create a new one with a **new IP address**. That's a feature, not a bug: it's exactly what lets the reconciliation model from 5.1 heal things without asking permission.

But it creates an obvious problem. If your Pod's IP address can change at any moment, what does another part of your system — a frontend calling a backend API, or a client outside the cluster — actually connect *to*? Hard-coding a Pod IP would break the instant that Pod was replaced.

A **Service** is Kubernetes' answer: a stable virtual IP address and a stable DNS name that never change for the Service's lifetime, sitting in front of a shifting set of Pods and load-balancing traffic across whichever ones currently qualify. "Currently qualify" is doing real work in that sentence, and the mechanism behind it is the same one you already met in Part 2: **label selectors**.

A Service doesn't point at specific Pods by name or IP. It specifies a label selector, and Kubernetes continuously computes the set of Pods whose labels match that selector — that live, continuously recomputed set is called the Service's **Endpoints** (or, in newer Kubernetes versions, `EndpointSlices`). Whenever a Pod is created, destroyed, or has its labels changed, the set of matching Endpoints is recalculated immediately, with no manual bookkeeping. This is the thread that ties the whole object model in this chapter together: a Deployment stamps a label onto every Pod it creates; a Service selects Pods by that exact same label; neither object has to know the other exists by name, only by the label they happen to agree on.

Here's a Service for `hello-api`:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: hello-api-svc
spec:
  selector:
    app: hello-api
  ports:
    - port: 80
      targetPort: 8080
  type: ClusterIP
```

Walk the selector match concretely: the Deployment in Part 2 stamps `app: hello-api` onto every Pod its ReplicaSet creates. This Service's `spec.selector` is `app: hello-api`. Because those two labels are identical, every one of the three Pods that Deployment is running right now is a matching Endpoint for this Service — automatically, with no reference to the Deployment's name anywhere in the Service's manifest. If the Deployment scales to 10 replicas, the Service now load-balances across 10 Endpoints; if it rolls out a new version, the new Pods (still labeled `app: hello-api`) slot straight into the Endpoint set as they become ready, and the old ones drop out as they're terminated — all without a single edit to the Service.

`spec.ports` maps the Service's own port (`port: 80`, what clients connect to) to the port the container actually listens on (`targetPort: 8080`) — these are allowed to differ, and frequently do, precisely so a Service can present a conventional port (80, 443) in front of an application listening on whatever port it prefers internally.

This is also exactly why getting the selector wrong is such a common, quiet failure: if a Service's `selector` doesn't match any Pod's labels — a typo, a label that was renamed on one side and not the other — the Service is created successfully, gets its virtual IP, and simply has **zero Endpoints**. Nothing errors. Nothing crashes. Connections to the Service just fail or hang, because there is genuinely nothing behind it to forward to. This exact failure is the bug in this session's exercise.

---

## Part 4: ClusterIP, NodePort, and LoadBalancer — which one, and why

A Service's `spec.type` controls *where* that stable address is reachable from. Three types cover the overwhelming majority of real usage (Week 6 goes deep on the networking underneath all three):

- **`ClusterIP`** (the default, used above): a virtual IP reachable only from *inside* the cluster. This is what you want for the normal case of one internal service talking to another — a frontend Pod calling a backend Service, a backend calling a database Service — where nothing outside the cluster ever needs to reach it directly.
- **`NodePort`**: everything `ClusterIP` gives you, plus a specific port (from a reserved range, typically 30000–32767) opened on *every node* in the cluster, forwarding to the Service. Any node's IP, on that port, reaches the Service — even a node that isn't running any of the matching Pods. In practice, `NodePort` is mostly a stepping stone: it's how you expose something for a quick test, or the low-level mechanism another layer builds on top of, rather than how most production traffic is intentionally routed in.
- **`LoadBalancer`**: everything `NodePort` gives you, plus it asks the cloud provider Kubernetes is running on (AWS, GCP, Azure, etc.) to provision an actual external load balancer that routes internet traffic to the NodePort underneath it. This is the standard way to expose a service to the public internet from a cloud-hosted cluster — one field (`type: LoadBalancer`) triggers real cloud infrastructure being created on your behalf.

The decision in practice is almost always straightforward: internal-only traffic gets `ClusterIP` (the overwhelming majority of Services in a real cluster are this type), and anything that needs to be reachable from outside the cluster gets `LoadBalancer` — `NodePort` shows up far more often as a debugging tool or a building block than as a deliberate, permanent choice.

---

## A Worked Scenario: Tracing One Request, End to End

Put Parts 2 through 4 together and trace an actual request. Assume the `hello-api` Deployment (3 replicas) and the `hello-api-svc` Service from Parts 2–3 are both running, and something inside the cluster — say, a frontend Pod — makes a request to `http://hello-api-svc`.

**Step 1 — DNS resolution.** Kubernetes' internal DNS (CoreDNS) resolves the name `hello-api-svc` (short for `hello-api-svc.default.svc.cluster.local`) to the Service's stable ClusterIP — something like `10.96.34.12`. That IP never changes for the life of the Service, regardless of what's happening to the Pods behind it.

**Step 2 — the Service's virtual IP intercepts the connection.** The ClusterIP isn't assigned to any real network interface; it's a virtual address that the cluster's networking layer (`kube-proxy`, via iptables or IPVS rules programmed for every Service) recognizes and intercepts. This is the mechanism that makes "one stable address, many changing backends" actually work at the packet level.

**Step 3 — label selector match determines the candidate set.** Before any packet moves, the Endpoints controller has already been continuously computing which Pods match `app: hello-api`. Right now that's exactly the 3 Pods the Deployment's ReplicaSet is running — call them Pod A, Pod B, and Pod C, each with its own real Pod IP.

**Step 4 — load-balancing picks one.** `kube-proxy`'s rules pick one of the 3 matching Endpoints — by default, roughly even random distribution across the current set — and rewrite the connection to go to that one Pod's real IP and `targetPort` (8080). Say it picks Pod B.

**Step 5 — the request executes inside a specific container.** The connection arrives at Pod B's network namespace on port 8080, where the `hello-api` container is actually listening, and the request executes there, inside that one specific container, on that one specific node.

Now replace Pod B mid-flight with a rolling update or a crash. The Endpoints controller notices immediately — Pod B drops out of the matching set the moment it stops being Ready, and its eventual replacement (also labeled `app: hello-api`, because the Deployment's Pod template stamps that label on every Pod it creates) joins the set as soon as it's Ready. The frontend Pod never sees any of this: it only ever knew `hello-api-svc`'s stable ClusterIP, and every layer underneath that address absorbed the churn. That is the entire value proposition of a Service, made concrete: label selectors turn "a shifting set of ephemeral Pods" into "one address that always works," with the Deployment/ReplicaSet on one side and the Service on the other agreeing on nothing but a label.

---

## Points to Remember

- **A Pod, not a container, is the smallest deployable unit in Kubernetes** — one or more containers sharing network and storage, scheduled together; the overwhelming common case is one container per Pod, with a second (sidecar) container only justified when it's genuinely tied to that Pod's own lifecycle.
- **A Deployment manages a ReplicaSet, which manages Pods** — you almost never create bare Pods or ReplicaSets directly, because a Deployment gives you declarative rollouts (change the image, the controller handles the rollout) and self-healing (5.1's reconciliation model) as a single package.
- **A Service solves the "Pods are ephemeral" problem** with a stable virtual IP and DNS name that never changes, sitting in front of a shifting set of Pods.
- **Label selectors are the mechanism connecting a Service to its Pods**, and the thread tying the whole object model together — a Deployment stamps labels onto the Pods it creates, and a Service selects Pods by that exact label, with neither object referencing the other by name. A selector that doesn't match any Pod produces a Service with zero Endpoints, silently — no error, no crash, just nothing behind the address.
- **`ClusterIP` (internal only, the default), `NodePort` (a port on every node, mostly a stepping stone), and `LoadBalancer` (provisions a real external cloud load balancer)** cover the large majority of real Service usage; Week 6 covers the cluster networking underneath all three in depth.
- **The Core/Pro framing applies here too:** writing a correct Deployment + Service pair with a matching label selector is Core-path fluency every developer needs; using label selectors deliberately to split traffic across two coexisting versions of an app (this session's Pro-path project) is the architect-level extension, and a direct forward-pointer to Week 8's progressive-delivery content.

---

## Quick Check: Fill in the Blanks

1. The smallest deployable unit in Kubernetes is the __________, not a bare container.
2. A Deployment manages a __________, which in turn manages Pods.
3. A Service identifies which Pods to send traffic to using a __________ that matches labels on the Pod template.
4. A Service whose selector matches no Pods ends up with zero __________, and simply has nothing behind it — no error is raised.
5. The Service type that provisions a real external cloud load balancer is __________.

**Answers:** 1. Pod — 2. ReplicaSet — 3. label selector — 4. Endpoints — 5. LoadBalancer

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.2-quiz.md`](../../assessments/quizzes/week-05/session-5.2-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.2-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.2-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Fix the Broken Selector.** You'll be given a Deployment and Service pair where the Service's label selector doesn't actually match the Deployment's Pod template labels — a genuinely common real-world mistake — and your job is to find it using the same reasoning this chapter's worked scenario walked through, then fix it. Full instructions: [`codebase/exercises/week-05/session-5.2/`](../../codebase/exercises/week-05/session-5.2/).

## Pro path — extended challenge

Design a Deployment + Service pair for a scenario where two versions of an app need to run simultaneously for a canary-style traffic split, using label selectors deliberately to control which Pods a Service targets — a forward-pointer to Week 8's progressive delivery content, using nothing but the object model from this chapter.

## What's next

Session 5.3 — **ConfigMaps, Secrets & Configuration Management** — covers keeping configuration out of container images, building directly on the Pod template you now understand in full.
