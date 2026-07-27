# Session 5.1: Kubernetes' Actual Job

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Week 4 solved a real problem: given one machine, how do you package an application with everything it needs so it runs the same way everywhere. Docker answers that well. But "one machine" is doing a lot of quiet work in that sentence. Production systems don't run on one machine — they run on tens, hundreds, sometimes thousands of them, and machines fail, get overloaded, need patching, and get added and removed constantly. The moment you have more than one machine, a new category of question shows up that Docker was never built to answer: *which machine runs which container, what happens when that machine disappears, and who's watching to make sure the right things stay running even while all of that churn is happening underneath.*

Kubernetes exists to answer that question. Not "how do I run a container" — Week 4 already answered that — but "how do I keep the right containers running, on the right number of machines, correctly, when machines and containers fail constantly and nobody is sitting at a keyboard babysitting it." This chapter is about the actual mechanism Kubernetes uses to do that: the control-loop, desired-state model. Understanding this one idea well is worth more than memorizing any number of `kubectl` subcommands, because almost everything else in Kubernetes — self-healing, scaling, rolling updates, the entire object model you'll meet in Session 5.2 — is the same mechanism, applied over and over to different kinds of state.

---

## Part 1: The Problem Kubernetes Actually Solves

### It's 3 a.m. and a machine just died

Here's the scenario that actually motivates everything in this chapter. You have a service running in a container, on a machine, serving real traffic. At 3 a.m., that machine's disk controller fails, or the kernel panics, or the cloud provider quietly reclaims the underlying host for maintenance — it doesn't matter which; machines fail, at scale, on a schedule you don't control and can't predict. The container that was running on that machine is now simply gone. Nothing is serving that traffic anymore.

If running containers on one machine is a solved problem, this is the problem that's left: **who notices, and what do they do about it?** Without something actively watching, the honest answer is "nobody, until a human on call gets paged by an alert, wakes up, figures out what died, finds a healthy machine, and manually starts a replacement container on it." That's slow, error-prone, and doesn't scale past a handful of services before it consumes an entire team's on-call rotation.

The naive fix — write a script that starts three containers — doesn't actually solve this. A script that runs once and starts three containers is a **point-in-time action**: it tells the system to do something, and once it's done, the script has no further opinion about whether those three containers stay running. If one dies five minutes later, the script isn't watching; it already exited. You could re-run it on a cron schedule, but now you're polling blind, restarting things that might already be fine, and racing your own script against real failures with no coordination.

### What's actually hard here isn't running containers — it's coordinating across machines under failure

Concretely, the problems that show up the moment you have more than one machine and you're not the one running commands by hand:

- **Placement** — given ten machines with different amounts of free CPU and memory, which one should a new container actually run on, so you don't accidentally pack five memory-hungry containers onto the one machine that can't hold them?
- **Failure detection** — when a machine or a container silently stops working, something has to *notice*, continuously, without a human watching a screen.
- **Recovery** — once a failure is detected, something has to *act* — start a replacement, and specifically start it somewhere healthy, not naively retry on the machine that just died.
- **Scaling** — "we need five copies of this instead of three" has to be a single, safe instruction, not five people each manually starting one more container and hoping nobody double-books a machine.
- **Rollouts** — deploying a new version across many running copies, without taking all of them down and causing an outage, is its own coordination problem layered on top of everything above.

None of this is really about containers anymore — Docker already solved "run this container correctly on this machine." This is a distributed-systems coordination problem: keeping a *fleet* of containers, across a *fleet* of machines, matching what you actually want, continuously, without a human in the loop for every individual failure. That's Kubernetes' actual job.

---

## Part 2: The Control-Loop / Desired-State Model

### Declarative, not imperative

The core idea Kubernetes is built on is a genuine shift in paradigm, not just a bigger tool for the same job. Compare two ways of expressing "I want three copies of this container running":

**Imperative** ("run this script"): *"Start container A. Start container B. Start container C."* This is a sequence of one-time commands. Once executed, the system has no further relationship to that intent — it did what it was told, and it's finished. If container B crashes an hour later, nothing about this instruction causes anything to happen; the script already ran to completion and nobody re-invokes it unless a human or a cron job does.

**Declarative / reconciling** ("ensure three are always running"): *"The desired state is: 3 replicas of this container should be running, at all times."* This isn't a command that executes once — it's a standing statement of intent that something else is continuously responsible for making true. That "something else" is a **controller**: a piece of software running an endless loop that (1) observes the actual state of the world, (2) compares it against the declared desired state, and (3) takes action to close any gap it finds — then goes back to step 1 and does it again, forever.

This loop — observe, compare, act, repeat — is called a **reconciliation loop**, and it's the single mechanism underneath essentially everything Kubernetes does. You never tell Kubernetes "start three containers." You tell it "three should be running," and a controller takes that as a permanent, standing responsibility rather than a one-time task.

### Watching reconciliation actually catch a failure

Walk through this concretely, with a controller responsible for keeping 3 replicas of a web-server container running:

1. **Desired state, as declared by you:** 3 replicas of `webapp` should be running.
2. **Actual state, as observed by the controller right now:** 3 replicas are running (`webapp-a1`, `webapp-b2`, `webapp-c3`). Desired matches actual — the controller compares, finds no gap, and does nothing. This is the normal, boring, overwhelming majority of every reconciliation loop's life: check, confirm everything already matches, sleep briefly, check again.
3. **A failure happens:** the machine running `webapp-b2` crashes. `webapp-b2` is gone. Nobody told the controller this happened — it isn't an event pushed to the controller by the failing machine (a dead machine can't reliably push anything). It's something the controller discovers on its *next* observation pass.
4. **The controller's next loop iteration:** it re-observes actual state. Now it sees only 2 running replicas (`webapp-a1`, `webapp-c3`) against a desired state of 3. That's a gap: actual state no longer matches desired state.
5. **Reconciliation action:** the controller doesn't need to be told what to do about this specific failure — the general rule ("make actual match desired") already implies the fix. It requests a new replica be scheduled and started on some healthy machine — say, `webapp-d4` on a machine that's still up.
6. **Next loop iteration:** actual state is now 3 replicas again. Desired matches actual. The controller goes quiet again, until the next discrepancy.

Notice what didn't happen anywhere in that sequence: nobody wrote failure-specific code for "what to do when a machine crashes at 3 a.m." The controller doesn't have a special case for that. It has exactly one job — continuously reconcile actual state toward desired state — and a machine crash is just one of many possible ways actual state can drift from desired state. Self-healing isn't a separate feature bolted onto Kubernetes; it's what the same generic reconciliation loop looks like when the discrepancy happens to be caused by a hardware failure rather than, say, someone changing the desired replica count on purpose.

---

## Part 3: The Control Plane and Worker Nodes

To make "declare desired state, and something reconciles it" concrete, you need to know what that "something" actually is — the small set of components, together called the **control plane**, that do this job, plus the machines that actually run your containers, called **worker nodes** (or just **nodes**).

### The API server — the front door

The **kube-apiserver** is the single entry point everything talks to — every `kubectl` command, every controller, every node, all of it goes through the API server. It exposes a REST API representing the cluster's state as a set of objects (Deployments, Pods, Services, and so on — Session 5.2's subject), validates anything written to it, and is the only component that talks directly to the cluster's storage. Nothing else — not the scheduler, not the kubelet on a node, not another controller — is allowed to reach into storage directly. This matters architecturally: it means there's exactly one place authorization, validation, and consistency get enforced, instead of every component needing its own copy of that logic.

### etcd — the one source of truth

**etcd** is a distributed, consistent key-value store, and it holds the cluster's entire state: every object's desired configuration, and the last-observed status of the actual world, as reported back by nodes. When you run `kubectl apply -f deployment.yaml`, what actually happens is: `kubectl` sends that desired state to the API server, which validates it and writes it into etcd. etcd is the durable record of "what did the user ask for" — if etcd is healthy, the cluster's intended state survives even if every other control-plane component restarts, because they all just re-read it from etcd on the way back up.

### The scheduler — deciding placement

The **kube-scheduler** watches the API server for Pods that have been declared (written to etcd) but not yet assigned to a node, and decides which node each one should run on. It does this by filtering out nodes that can't satisfy a Pod's requirements (not enough free CPU/memory, a required label missing, and — relevant from Session 5.4 onward — a required GPU resource not available on that node) and then ranking the nodes that remain to pick a good placement (spreading load, respecting affinity rules, and so on). The scheduler's decision — "this Pod goes on that node" — is itself just a write back to the API server (and so to etcd); the scheduler never contacts a node directly to tell it to start anything.

### The kubelet — actually running things, on every node

Each worker node runs an agent called the **kubelet**. The kubelet is the component that closes the loop between "the control plane decided this Pod belongs on this node" and "a container is actually running." It continuously watches the API server for Pods assigned to *its* node, and for each one, tells the local container runtime (the same kind of engine Week 4 covered) to actually start the containers. Just as importantly, the kubelet continuously reports back — to the API server, and so into etcd — what's *actually* happening on that node: which containers are running, which have crashed, current resource usage. This report is exactly the "observe actual state" step of the reconciliation loop, done locally, on every node, all the time.

### Putting it together: what `kubectl apply` actually does

When you run `kubectl apply -f deployment.yaml` declaring "3 replicas of `webapp`": `kubectl` sends the desired state to the **API server**, which validates and writes it into **etcd**. A controller (in this case, the Deployment/ReplicaSet controller, which you'll work with directly in Session 5.2) notices, via the API server, that 3 Pods are desired but 0 exist, and creates 3 Pod objects — again, just writes to the API server/etcd. The **scheduler** notices 3 unscheduled Pods, picks a node for each, and writes that assignment back. Each node's **kubelet** notices a Pod has been assigned to it, and actually starts the container via the local runtime — then keeps reporting that Pod's real status back, forever, for as long as the Pod exists. Every one of those hand-offs is the same shape: watch the API server for something relevant, act, write the result back. That repeated pattern, across several different controllers each responsible for a different slice of state, is the whole mechanism.

---

## Part 4: Why the Same Mechanism Gives You Self-Healing, Scaling, and Rollouts

This is the part worth sitting with, because it's the actual payoff of the whole model: self-healing, scaling, and rolling updates aren't three separate features Kubernetes happens to also have. They fall out of exactly the same reconciliation loop, just triggered by three different *reasons* the desired state and actual state stop matching.

- **Self-healing** is reconciliation triggered by an *unplanned* discrepancy — a Pod crashes, or a node goes offline, and actual state silently drops below desired state without anyone asking for that to happen. The controller doesn't know or care *why* the count dropped; it just sees fewer running Pods than declared, and starts more. This is exactly the walk-through from Part 2.
- **Scaling** is reconciliation triggered by a *deliberate* change to the desired state itself. You (or an autoscaler, later in Week 6) change "3 replicas" to "10 replicas" in the declared desired state. Nothing about the controller's logic changes at all — it runs the exact same comparison, finds actual state (3) now short of desired state (10), and starts 7 more. Scaling isn't a distinct code path; it's the identical reconciliation loop reacting to a different kind of gap.
- **Rolling updates** are reconciliation triggered by a change to *what* the desired Pods should look like — a new container image version — rather than how many there should be. The controller has to reconcile toward "N Pods running, and they should be running the new image" without ever letting the number of *healthy* Pods drop to zero along the way, which is why this one needs a bit more coordination than a flat replica count. Session 8.2 in this program goes deep on the actual rollout strategies (rolling, blue-green, canary); the point to plant here is just that a rollout is still fundamentally the same reconciliation idea — desired state changed, actual state hasn't caught up yet, something is closing that gap — layered with extra care about the order and pace of the transition.

The reason this matters, beyond being a tidy explanation: it means learning Kubernetes isn't learning a list of unrelated features. Once you genuinely understand the control-loop / desired-state model from Part 2, self-healing, scaling, and (at a first-principles level) rollouts stop being three things to memorize separately — they're one idea, applied to three different kinds of drift between what you asked for and what's actually true.

---

## A Worked Scenario: A Node Dies at 3 a.m.

Trace this all the way through the control plane, component by component, exactly as it would really happen.

**Before the failure.** A Deployment declares 3 replicas of `webapp`, written into etcd via the API server. The scheduler placed one Pod each on `node-1`, `node-2`, and `node-3`. Each node's kubelet is running its assigned container and reporting healthy status back to the API server on a regular interval — this is usually described as the kubelet sending a periodic "heartbeat," updating that node's status in etcd so the rest of the cluster knows it's alive and healthy.

**T+0: `node-2` crashes.** Total, unrecoverable failure — kernel panic, hardware fault, doesn't matter which. The kubelet on `node-2` was in the middle of its normal reporting cycle, and simply stops. No graceful shutdown message gets sent anywhere; there's no "I'm dying" event, because the machine that would send it is the one that just died.

**T+0 to T+~40s: silence, not yet failure.** The control plane doesn't instantly know `node-2` is dead — a node going briefly quiet (a network blip, a slow GC pause) looks identical, at first, to a node that's actually gone. The control plane (specifically, a component called the **node controller**, running the same watch-observe-act loop as everything else) is watching for each node's heartbeat and gives it a grace period — by default on the order of tens of seconds — before concluding anything. This matters: reconciling too eagerly on a false signal would mean rescheduling Pods off of nodes that were actually fine, causing unnecessary churn.

**T+~40s: the node is marked `NotReady`.** Once `node-2`'s heartbeat has been missing longer than the grace period, the node controller updates that node's status in etcd to `NotReady`. This is itself just reconciliation at the node level: "this node's actual observed state (silent) doesn't match its last-known-good state (healthy)," so the recorded status is corrected.

**Shortly after: the Pod is marked for eviction.** After a further grace period specifically for Pods (giving a brief window in case the node recovers), the node controller treats Pods that were running on a `NotReady` node as no longer actually running — `node-2` can't be trusted to still be executing them correctly, and it certainly isn't reporting status for them anymore. The Pod that was on `node-2` gets marked for deletion/replacement.

**The Deployment's controller notices the gap.** Watching the API server as always, it now sees 2 healthy replicas where 3 are desired — exactly the Part 2 walk-through, just with a real node failure as the cause instead of a toy example. It creates a new Pod object to make up the difference.

**The scheduler places the replacement — deliberately not back on `node-2`.** It sees a new unscheduled Pod, filters out `node-2` (which is marked `NotReady` and so unschedulable), and assigns the replacement to a healthy candidate, say `node-1` or a fresh `node-4`, based on available capacity.

**The kubelet on the chosen node starts the container.** It notices the new assignment, tells its local container runtime to start `webapp`, and begins reporting that Pod's health back — closing the loop. Actual state is 3 healthy replicas again; desired state is 3; the system goes quiet until the next discrepancy.

Total elapsed time from failure to a replacement running is usually well under a couple of minutes — no human paged, no manual intervention, nobody woke up. That's not a special "handle node death" feature. It's the same generic reconciliation loop from Part 2, running continuously, at every layer of the control plane, quietly doing its one job.

---

## Core path vs. Pro path in this session

The **Core-path** takeaway a working developer needs: Kubernetes doesn't run your containers directly so much as it continuously enforces a promise you made about how many should be running and what they should look like — and that promise survives machine failures without you personally doing anything, as long as you actually declared it correctly in the first place (a Deployment with the right replica count, not a one-off `kubectl run`).

The **Pro-path** trade-off an architect owns: reconciliation loops have real, tunable timing parameters — how long to wait before declaring a node dead, how aggressively to reschedule, how many replicas can be unavailable at once during a rollout — and every one of those is a trade-off between reacting fast (risking unnecessary churn on a transient blip) and reacting conservatively (risking a slower recovery from a real failure). Designing those settings for a specific workload's actual failure tolerance, not just leaving every default in place, is exactly the kind of judgment call that separates "I can run `kubectl apply`" from "I can be trusted to own this cluster's reliability."

---

## Points to Remember

- **Kubernetes solves a coordination problem, not a "run a container" problem** — placement across machines, failure detection, recovery, scaling, and rollouts, all across a fleet of machines that fail on their own schedule, not yours.
- **The control-loop / desired-state model is declarative, not imperative:** you declare what should be true ("3 replicas running"), and a controller continuously observes actual state, compares it to desired state, and reconciles any gap — forever, not once.
- **The control plane has four components worth knowing at an intuitive level:** the **API server** (the single front door everything talks through), **etcd** (the durable source of truth for desired and last-observed state), the **scheduler** (decides which node runs a new Pod), and the **kubelet** (runs on every node, actually starts containers, and reports real status back).
- **Self-healing, scaling, and rolling updates are the same mechanism**, not three separate features — they're reconciliation triggered by three different kinds of gap: an unplanned failure, a deliberate change to replica count, or a deliberate change to what a Pod should be running.
- **A node crashing at 3 a.m. is handled by ordinary reconciliation:** a missed heartbeat leads to the node being marked `NotReady`, its Pods get marked for replacement, the Deployment's controller notices the shortfall, the scheduler places a replacement on a healthy node, and the new node's kubelet starts it — no human required, and no special-cased "node death" logic anywhere in the chain.
- **The Core/Pro framing applies here too:** knowing that reconciliation gives you self-healing "for free" is Core-path fluency; tuning the actual timing and thresholds that govern how aggressively a cluster reconciles, for a specific workload's real failure tolerance, is Pro-path, architect-owned judgment.

---

## Quick Check: Fill in the Blanks

1. Kubernetes' actual job is coordinating containers across a __________ of machines, not running any single container on any single machine — that part was already solved in Week 4.
2. In the declarative model, you declare a __________ state, and a controller continuously reconciles the actual state toward it.
3. The repeating observe-compare-act cycle a controller runs, forever, is called a __________ loop.
4. __________ is the durable, consistent key-value store holding the cluster's entire desired and last-observed state.
5. The __________ decides which node a newly created Pod should run on, based on available resources and constraints.
6. The __________ runs on every worker node, actually starts containers via the local runtime, and reports real Pod status back to the control plane.

**Answers:** 1. fleet — 2. desired — 3. reconciliation — 4. etcd — 5. scheduler — 6. kubelet

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.1-quiz.md`](../../assessments/quizzes/week-05/session-5.1-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.1-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"What problem is Kubernetes actually solving that running `docker run` on a single machine doesn't already solve?"*
2. *"Explain the control-loop / desired-state model in your own words, with a concrete example of it catching a real failure."*
3. *"Walk me through, component by component, what actually happens between running `kubectl apply` and a container running on a node."*
4. *"Why do self-healing, scaling, and rolling updates all count as 'the same mechanism' rather than three separate Kubernetes features?"*
5. *"A node running one of your Pods just went completely dark. Walk me through what the control plane does, step by step, until a replacement is running."*

---

## Core path — guided activity

**Build a Reconciliation Loop Simulator.** You'll write a small Python script (standard library only) that takes a desired replica count and a list of currently-running simulated Pod IDs, computes the gap between them, and prints exactly the actions a real controller would take — start N Pods, or stop N Pods. No cluster required; the point is to make the reconciliation concept concrete and interactive by actually running it yourself. Full instructions: [`codebase/exercises/week-05/session-5.1/`](../../codebase/exercises/week-05/session-5.1/).

## Pro path — extended challenge

You'll extend the same simulator to handle a **node failure** scenario: some simulated Pods become unreachable because the simulated node they were running on goes down, and your reconciler has to detect that and reschedule those Pods onto the remaining healthy simulated nodes — the same trade-offs (how aggressively to reschedule, how to pick a healthy target) an architect has to reason about for a real cluster. Full instructions: [`chapters/session-5-1-kubernetes-actual-job/project/index.html`](../../chapters/session-5-1-kubernetes-actual-job/project/index.html).

## What's next

Session 5.2 — **Pods, Deployments & Services** — takes the control-loop model from this chapter and grounds it in the actual Kubernetes objects (Pods, Deployments, Services) you'll interact with directly, from first principles.
