# Session 6.1: Cluster Networking & the CNI

**Week:** 6 — Kubernetes at Production Scale
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Week 5 gave you the object model — Pods, Deployments, Services — and the control-loop mechanism that keeps them running. All of that quietly assumed something you never had to think about: that any Pod can talk to any other Pod, on its own IP address, no matter which node either one happens to land on. You called a Service by name, traffic showed up at a healthy Pod, and it worked. That assumption isn't magic and it isn't free — it's a specific, deliberate design decision Kubernetes makes about networking, and something has to actually implement it underneath every cluster you'll ever operate.

That "something" is the **CNI** — the Container Network Interface — and this chapter is about what it actually does, why the choice of CNI plugin is a real architectural decision (not an install-time footnote), and the two mechanisms built on top of the flat network — **NetworkPolicy** and **DNS** — that let you say who's allowed to talk to whom, and how anything finds anything else by name. This matters more, not less, once GPU workloads are in the mix: a model-serving Pod moving gigabytes of tensors between nodes cares about network throughput in a way a stateless web app usually doesn't, and a shared GPU cluster serving multiple teams' models absolutely needs traffic isolation between tenants who happen to share the same hardware. Networking is usually invisible right up until the day it's the reason a rollout hangs, a model server can't reach its feature store, or one team's compromised Pod can suddenly see another team's traffic.

---

## Part 1: The Flat Network Model Kubernetes Assumes

### Every Pod gets its own IP, full stop

Kubernetes networking rests on one foundational rule, stated in the Kubernetes networking model itself: **every Pod gets its own unique IP address, and every Pod can reach every other Pod's IP directly, without NAT, regardless of which node either one is running on.** Not "every Pod on the same node" — every Pod, cluster-wide. This is a much stronger guarantee than Docker's default networking gives you on a single host, where containers on different hosts generally can't reach each other without you building a bridge, a tunnel, or exposing ports.

Concretely, this rule means: `webapp-a1` on `node-1` (with IP `10.244.1.5`) can open a connection directly to `webapp-b2` on `node-3` (with IP `10.244.3.9`), the same way it would connect to anything else on a normal network — no port mapping, no address translation rewriting one address into another along the way. The Pod making the connection sees the real IP of the Pod it's talking to, and vice versa. This is sometimes called the **IP-per-Pod model**, and every other networking feature in Kubernetes — Services, DNS, NetworkPolicy, Ingress — is built as a layer on top of this one flat, routable address space, not a replacement for it.

### Why "no NAT between Pods" is worth taking seriously

It's tempting to read "every Pod gets an IP" as a minor implementation detail. It isn't — it's the specific design choice that makes the rest of the platform simple. If Pod-to-Pod traffic needed NAT (rewriting source/destination addresses in flight, the way your home router does for every device behind it), every component that needs to know "who is actually talking to whom" — logging, NetworkPolicy enforcement, service meshes, observability tooling — would have to unwind that translation first. By guaranteeing a flat address space instead, Kubernetes lets every one of those components just look at the real, unmangled Pod IP and trust it. The cost of that guarantee is that *something* has to actually make a flat, routable, cluster-wide address space real, across however many nodes and however many hundreds or thousands of Pods are being created and destroyed continuously. Kubernetes itself does not implement that. It delegates it — and the thing it delegates to is the CNI.

<!-- HTML: what-is box — "What is the CNI, precisely?" -->
**What is... the CNI, precisely?** The **Container Network Interface (CNI)** is a *specification* — a standard contract describing how a container runtime should call out to a network plugin to set up (or tear down) networking for a container, and what that plugin is expected to hand back (an IP address, routes, and so on). Kubernetes itself doesn't ship a built-in implementation of Pod networking; it ships support for the CNI *spec*, and expects you to install a **CNI plugin** — a separate piece of software (Calico, Cilium, the AWS VPC CNI, and others, all covered in Part 3) that actually does the work of fulfilling the IP-per-Pod, no-NAT guarantee. This is a deliberate, pluggable boundary: exactly like the container-runtime interface you met in Week 4, Kubernetes defines what has to be true and leaves the how to interchangeable plugins.

---

## Part 2: What a CNI Plugin Actually Does

When the kubelet on a node needs to start a new Pod, it doesn't set up that Pod's networking itself. It calls out to the installed CNI plugin and asks it to do three specific jobs, every single time a Pod is created:

1. **Allocate an IP address to the Pod.** The CNI plugin owns a pool of IP addresses for its node (or a range carved out of a larger cluster-wide pool) and hands out one unused address to the new Pod's network namespace. It also has to make sure that address is actually unique cluster-wide — two Pods on different nodes must never collide, or the flat-address-space guarantee from Part 1 breaks immediately.
2. **Wire up routes so that address is reachable from everywhere else.** Handing out an IP is useless if nothing else in the cluster knows how to reach it. The CNI plugin has to update routing — on the node itself, and depending on the plugin's design, on other nodes or in the underlying network fabric — so that traffic addressed to the new Pod's IP actually gets there, from any other node, without NAT.
3. **Enforce NetworkPolicy, if any policy applies.** Part 4 of this chapter covers NetworkPolicy in depth, but the important thing to know now is: **NetworkPolicy objects are meaningless without a CNI plugin that actually enforces them.** Kubernetes lets you *declare* a NetworkPolicy through the API server exactly like any other object, but the API server does not enforce traffic rules — that enforcement is, again, delegated to the CNI plugin. A cluster running a CNI plugin with no NetworkPolicy support will silently accept NetworkPolicy objects (they'll sit validly in etcd) and simply never enforce a single one of them. This is a real, common production mistake, and it's exactly why the choice of CNI plugin (Part 3) is a decision with actual teeth, not a formality.

<!-- HTML: code-window — CNI plugin's job, one Pod creation -->
```
kubelet decides: Pod "model-server-x7q2" needs to start on this node

kubelet -> calls the installed CNI plugin's binary, passing Pod metadata

CNI plugin:
  1. ALLOCATE   pick an unused IP from this node's range, e.g. 10.244.4.17
  2. WIRE ROUTES  update local routing (and/or the network fabric) so
                  10.244.4.17 is reachable from every other node, no NAT
  3. ENFORCE      if any NetworkPolicy selects this Pod, program the
                  node's packet filtering so only allowed traffic reaches it

CNI plugin -> hands the assigned IP back to the kubelet
kubelet    -> finishes starting the Pod's containers with that networking in place
```

### The mechanism underneath: routing, not magic

Different CNI plugins implement "wire up routes so this works cluster-wide" in genuinely different ways — some build an **overlay network** (wrapping real Pod traffic inside another layer of packets that tunnels between nodes, at some CPU and latency cost), others program routes directly into the underlying cloud network fabric so Pod IPs are natively routable with no extra encapsulation at all. Part 3 is precisely about that difference, because it's the single biggest lever on network throughput and latency for anything moving serious volumes of data between Pods — which, for a GPU training or serving workload synchronizing large tensors between nodes, is not a hypothetical concern.

---

## Part 3: Choosing a CNI at Scale — Calico, Cilium, and the AWS VPC CNI

There is no single "correct" CNI plugin — the right choice is a genuine architectural trade-off, and it matters more, not less, once GPU workloads and multi-tenant clusters are involved. Three widely used options illustrate the actual axes of that trade-off:

- **Calico** — one of the most established CNI plugins, and a common default. Calico can run in a "pure routing" mode (using BGP to program real routes into the network, avoiding encapsulation overhead) or in an overlay mode (IP-in-IP or VXLAN) when the underlying network can't support native routing. Calico's NetworkPolicy support is mature and goes beyond the Kubernetes-native NetworkPolicy spec, with its own richer policy CRDs for more advanced rules (global policies, ordered rule evaluation) if you need them.
- **Cilium** — a newer generation of CNI built on **eBPF**, a Linux kernel technology that lets Cilium implement packet filtering and load-balancing directly inside the kernel, without the extra hop through traditional `iptables`-based rule chains many older plugins rely on. This generally gives Cilium a real throughput and latency advantage at high connection counts and rule-set sizes — a genuinely relevant property for a busy model-serving cluster with a lot of concurrent inference traffic. Cilium also supports transparent encryption of Pod-to-Pod traffic (via IPsec or WireGuard) and rich, identity-aware NetworkPolicy beyond the Kubernetes-native spec.
- **AWS VPC CNI** — instead of building an overlay network, this plugin assigns Pods real IP addresses directly out of the AWS VPC's own address space, making every Pod natively routable on the underlying cloud network with no encapsulation at all. This tends to give the best raw throughput on AWS specifically, at the cost of consuming real VPC IP addresses (a genuine capacity-planning constraint on large clusters) and needing careful subnet sizing up front. Its native NetworkPolicy support historically needed a companion component; more recent versions support policy enforcement directly.

<!-- HTML: real-world box — the axes that actually matter for a GPU cluster -->
**The axes that actually matter for a GPU/model-serving cluster:**
- **Throughput and latency overhead.** An overlay network (encapsulating every packet inside another packet) costs real CPU and adds real latency compared to native routing. For a training job synchronizing large gradient updates between nodes, or a serving cluster under heavy concurrent inference load, that overhead compounds — this is the single most consequential axis for a GPU-heavy cluster specifically.
- **NetworkPolicy support and expressiveness.** Not every CNI plugin enforces NetworkPolicy at all (Part 2's warning), and among those that do, the depth of what they can express varies — from Kubernetes' native, ingress/egress, label-selector-based rules (Part 4) to the richer, identity-aware, cluster-wide policy models Calico and Cilium each offer beyond the base spec.
- **Encryption overhead.** Encrypting Pod-to-Pod traffic (a real requirement for a multi-tenant cluster carrying sensitive model inputs or outputs) costs CPU on every node doing the encrypting and decrypting. That cost is real and worth benchmarking for your actual traffic volume before committing to it cluster-wide, not something to assume away.
- **IP address capacity.** A cloud-native CNI like AWS VPC CNI consumes real VPC IP addresses per Pod — at the scale of a large GPU cluster running many Pods per node, this is a genuine subnet-sizing constraint an architect has to plan for up front, not discover at scale.

There is no CNI that wins on every axis simultaneously — this is a real trade-off table an architect works through for a specific cluster's actual workload, not a "just pick the popular one" decision.

<details>
<!-- HTML: go-deeper details -->
<summary>Go Deeper: why does the CNI choice specifically affect GPU workloads more than typical web workloads?</summary>

A typical stateless web service exchanges small requests and responses — network overhead measured in microseconds rarely shows up in its actual latency budget. A distributed training job synchronizing gradients across many GPU nodes, or a model-serving deployment moving multi-megabyte tensors per inference request under high concurrency, moves far more data, far more often, between Pods that may be on different nodes. Encapsulation overhead, extra hops through `iptables` rule chains, or encryption cost — each individually small — compound at that volume in a way they simply don't for a typical CRUD service. This is exactly why "which CNI" graduates from an installation footnote to a genuine architectural decision the moment GPU workloads are the thing actually running on the cluster.
</details>

---

## Part 4: NetworkPolicy and DNS — Securing and Naming the Flat Network

### The default is allow-all, and that's worth pausing on

Here's the fact that surprises almost everyone the first time they hear it stated plainly: **by default, with no NetworkPolicy objects defined at all, every Pod in a Kubernetes cluster can reach every other Pod.** The flat, no-NAT network from Part 1 is, by default, also a fully open one. That's a reasonable default for a small, single-team, trusted cluster — and a real liability the moment multiple teams, multiple trust levels, or multiple tenants share the same cluster, which is exactly the shared-GPU-cluster scenario Week 6 is building toward (Session 6.5 goes deep on multi-tenancy specifically).

**NetworkPolicy** objects are how you move away from that default. A NetworkPolicy selects a set of Pods (via label selectors, the same mechanism Services use) and then declares rules about what traffic is allowed to or from those Pods — everything not explicitly allowed is denied, for any policy type the object actually specifies.

<!-- HTML: what-is box — the two policy directions, precisely -->
**What is... "default-allow" vs. "default-deny," precisely?** Before any NetworkPolicy selects a Pod, that Pod is **default-allow** — all ingress and egress traffic is permitted, because nothing has restricted it. The moment *any* NetworkPolicy's `podSelector` matches a Pod for a given direction (`Ingress`, `Egress`, or both, declared in that policy's `policyTypes`), that Pod flips to **default-deny for that direction** — only traffic explicitly allowed by *some* matching policy's rules gets through; everything else is dropped. This is why the common pattern is to deploy an explicit "deny-all" policy first (a policy with an empty `podSelector`, matching every Pod in the namespace, and no `ingress`/`egress` rules at all) and then add narrower "allow" policies on top of it — the deny-all establishes the default-deny baseline for the whole namespace, and each allow-policy is a specific, auditable exception carved out of it.

<!-- HTML: code-window — deny-all then allow -->
```
# Step 1: deny-all-ingress -- flips every Pod in this namespace to default-deny
podSelector: {}                # matches every Pod in the namespace
policyTypes: [Ingress]
# no `ingress:` rules at all -- nothing is explicitly allowed

# Step 2: a narrow allow, layered on top of the deny-all above
podSelector:
  matchLabels: {app: model-server}
policyTypes: [Ingress]
ingress:
- from:
  - namespaceSelector: {matchLabels: {team: platform}}
    podSelector: {matchLabels: {app: api-gateway}}
  ports:
  - port: 8443
```

Notice the shape of that second policy: it doesn't just say "allow traffic from `api-gateway`" — it names *both* a `namespaceSelector` (which namespace the caller has to be in) *and* a `podSelector` (which Pods within that namespace), plus a specific port. Real NetworkPolicy rules are almost always this specific in a production, multi-tenant cluster — a rule that only checks the Pod label and ignores which namespace it's in would accidentally allow a same-named Pod in an unrelated, untrusted namespace straight through.

### DNS: how anything finds anything else by name

Everything so far has been about IP addresses, but nobody writes application code that hardcodes `10.244.4.17`. Kubernetes runs an in-cluster DNS service — almost universally **CoreDNS** on modern clusters — specifically so Pods can find each other, and Services, by a stable name instead of a fragile IP.

Every Service gets a predictable DNS name of the form `<service-name>.<namespace>.svc.cluster.local` (often just `<service-name>` works too, from within the same namespace, thanks to DNS search-path defaults). When a Pod resolves that name, CoreDNS answers with the Service's stable **ClusterIP** — the same virtual IP from Session 5.2 that transparently load-balances across whichever real Pod IPs are currently healthy behind that Service. This is precisely why Services exist on top of the flat Pod network at all: individual Pod IPs come and go constantly as Pods are replaced (Session 5.1's reconciliation, applied to networking); a Service's DNS name and ClusterIP stay stable across every one of those replacements, so nothing calling it ever needs to know or care that the underlying Pod IPs changed underneath it.

<!-- HTML: quick-recap -->
**Quick recap — Part 4:**
- Default Kubernetes networking is default-allow, cluster-wide, with no NetworkPolicy defined — a real liability the moment a cluster is shared across teams or trust levels.
- A NetworkPolicy flips a matched Pod to default-deny *for whichever direction it specifies*; the common pattern is an explicit deny-all baseline, then narrow allow-policies naming both namespace and Pod selectors.
- CoreDNS gives every Service a stable, predictable DNS name that resolves to its stable ClusterIP — the actual mechanism behind "call it by name" service discovery, sitting on top of the flat, ever-churning Pod IP space underneath it.

---

## A Worked Scenario: The Model Server Nobody Can Reach

`model-server` runs in the `ml-serving` namespace, serving inference requests over port 8443. `api-gateway` runs in the `platform` namespace and is the only thing that should ever call it. After Session 6.5's multi-tenancy work lands on this cluster, a platform engineer deploys a namespace-wide `deny-all-ingress` NetworkPolicy across every application namespace, `ml-serving` included, as a baseline security posture.

The next morning, `api-gateway` starts failing every call to `model-server` with connection timeouts. Nothing about `model-server`'s Deployment, image, or resource limits changed. Here's the trace an architect actually runs through, in order:

1. **Confirm it's not a Pod-health problem first.** `kubectl get pods -n ml-serving` shows `model-server`'s Pods `Running` and passing readiness checks. This isn't a crash, a bad rollout, or a scheduling failure (Session 5.5's toolkit) — the Pod is genuinely up.
2. **Check what changed.** The deny-all-ingress policy landed in `ml-serving` recently — this is the actual suspect, and network changes are exactly the kind of "nothing about the app changed, but it broke anyway" failure that doesn't show up in `kubectl describe pod`'s usual failure signatures.
3. **Confirm the diagnosis.** `kubectl get networkpolicy -n ml-serving` shows `deny-all-ingress`, matching every Pod (`podSelector: {}`), `policyTypes: [Ingress]`, with no `ingress` rules — exactly the default-deny baseline from Part 4. There is currently no policy in `ml-serving` that explicitly allows anything in, including from `api-gateway`.
4. **Write the missing allow-rule, specifically, not broadly.** The fix isn't to delete the deny-all policy — that would undo the entire security posture Session 6.5 is about to build on. The fix is a second, narrow policy: allow ingress to Pods labeled `app: model-server`, only from Pods labeled `app: api-gateway` in the `platform` namespace specifically, only on port `8443` — exactly the two-selector shape from Part 4's code window.
5. **Confirm the fix is scoped correctly.** A NetworkPolicy that allowed `app: api-gateway` from *any* namespace, without the `namespaceSelector`, would technically "fix" the timeout — and would also accidentally let any other team's Pod that happened to also carry the label `app: api-gateway` straight through. Getting the namespace scoping right isn't pedantry; it's the entire point of writing the rule instead of just deleting the deny-all.

<!-- HTML: points-to-remember / core-pro framing -->
**Core path vs. Pro path in this session.** The Core-path takeaway a working developer needs: Kubernetes gives every Pod its own routable IP with no NAT, something called a CNI plugin is what actually makes that true, and NetworkPolicy is how you move a cluster from its default fully-open posture to an explicit allow-list, one narrow rule at a time. The Pro-path judgment an architect owns: picking a CNI isn't a one-time install decision — it's a standing trade-off between throughput, NetworkPolicy expressiveness, encryption cost, and IP capacity that has to be reasoned about specifically for the workload actually running (a GPU-heavy, multi-tenant serving cluster has different priorities than a small single-team web app), and writing NetworkPolicy rules that are precisely scoped — namespace *and* Pod selector, not one or the other — is what separates "traffic works again" from "traffic works again, and the isolation this policy exists for is still intact."

---

## Points to Remember

- **Every Pod gets its own IP, reachable from every other Pod, cluster-wide, with no NAT** — a much stronger guarantee than default single-host container networking, and the foundation everything else (Services, DNS, NetworkPolicy) is built on top of.
- **The CNI is a specification, not an implementation** — Kubernetes delegates the actual work of making the flat network real (IP allocation, routing, and NetworkPolicy enforcement) to a separate, pluggable CNI plugin you choose and install.
- **A CNI plugin does three jobs on every Pod creation:** allocate a unique IP, wire up routing so it's reachable cluster-wide without NAT, and — if it supports it — enforce any NetworkPolicy that selects that Pod.
- **NetworkPolicy objects do nothing on a CNI plugin that doesn't enforce them** — they'll validate and sit in etcd regardless, silently unenforced, which is a real and common production gap.
- **Calico, Cilium, and the AWS VPC CNI trade off differently** across throughput/overlay cost, NetworkPolicy expressiveness, encryption cost, and IP-address capacity — there's no universally "correct" choice, only the right trade-off for a specific cluster's actual workload.
- **Kubernetes networking defaults to fully open:** with no NetworkPolicy defined, every Pod can reach every other Pod. A NetworkPolicy flips a matched Pod to default-deny for whichever direction (`Ingress`/`Egress`) it declares; the standard pattern is an explicit deny-all baseline plus narrow, specifically-scoped allow-rules on top.
- **CoreDNS gives every Service a stable name resolving to a stable ClusterIP**, which is the actual mechanism behind "call it by name" service discovery sitting on top of individual Pod IPs that come and go constantly underneath.

---

## Quick Check: Fill in the Blanks

1. Kubernetes' networking model guarantees every Pod gets its own IP, reachable from every other Pod cluster-wide, with no __________ in between.
2. The __________ is a specification Kubernetes delegates to, describing how a plugin should set up Pod networking — Kubernetes doesn't implement Pod networking itself.
3. A CNI plugin does three jobs when a Pod is created: allocate an IP, wire up __________ so that IP is reachable cluster-wide, and enforce NetworkPolicy if it's supported.
4. Before any NetworkPolicy selects it, a Pod is __________ — all traffic in and out is permitted by default.
5. The common pattern for securing a namespace is an explicit __________ policy first, then narrow allow-policies layered on top of it.
6. __________ is the in-cluster DNS service (almost always CoreDNS) that resolves a Service's stable name to its ClusterIP.

**Answers:** 1. NAT — 2. CNI (Container Network Interface) — 3. routes/routing — 4. default-allow — 5. deny-all — 6. CoreDNS

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-06/session-6.1-quiz.md`](../../assessments/quizzes/week-06/session-6.1-quiz.md) · Answer key: [`assessments/answer-keys/week-06/session-6.1-quiz-answers.md`](../../assessments/answer-keys/week-06/session-6.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Kubernetes guarantees every Pod can reach every other Pod's IP directly, with no NAT. What actually implements that guarantee, and why doesn't Kubernetes just do it itself?"*
2. *"Walk me through exactly what happens, component by component, when a new Pod is created and needs networking set up."*
3. *"You inherit a cluster where NetworkPolicy objects exist and look correct, but traffic isolation clearly isn't happening. What's your first suspicion, and how do you confirm it?"*
4. *"Compare Calico, Cilium, and the AWS VPC CNI on the specific axes that matter for a GPU-heavy, multi-tenant serving cluster."*
5. *"Explain default-allow vs. default-deny in Kubernetes NetworkPolicy, and why a rule that only checks a Pod label without a namespace selector can be a real security gap."*

---

## Core path — guided activity

**Complete a NetworkPolicy Suite for a Model-Serving Namespace.** You'll fill in a partially-written NetworkPolicy set — a deny-all baseline plus a narrowly-scoped allow-rule — so that a `model-server` Pod in one namespace can only be reached by an `api-gateway` Pod in another, and nothing else. No live cluster required; the manifests are written and validated for correctness by hand and with `yaml.safe_load`, the same way Week 5's manifest exercises were. Full instructions: [`codebase/exercises/week-06/session-6.1/`](../../codebase/exercises/week-06/session-6.1/).

## Pro path — extended challenge

You'll design a **full NetworkPolicy suite for a multi-tenant, shared GPU cluster namespace layout** — multiple team namespaces that must never reach each other directly, a shared `model-registry` namespace every team may call on a specific port, and a `monitoring` namespace that must be able to scrape every team's Pods on a metrics port, without punching a hole in anything else. Full instructions: [`chapters/session-6-1-cluster-networking-and-the-cni/project/index.html`](../../chapters/session-6-1-cluster-networking-and-the-cni/project/index.html).

## What's next

Session 6.2 — **Storage in Kubernetes** — moves from networking to the other piece of infrastructure a stateless-by-default Pod model has to bolt on: persistent volumes, storage classes, and what changes once a workload actually needs to keep data across restarts.
