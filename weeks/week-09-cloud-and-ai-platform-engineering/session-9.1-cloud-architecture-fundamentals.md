# Session 9.1: Cloud Architecture Fundamentals

**Week:** 9 — Cloud & AI Platform Engineering
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every session from here through the end of Week 9 — landing zones and account structure, platform engineering, the building blocks of an AI platform, the LLM gateway — assumes you already have a shared vocabulary for what a cloud provider actually gives you. That vocabulary isn't AWS-specific, or GCP-specific, or Azure-specific, even though every provider names things slightly differently and each has its own console full of hundreds of services. Underneath the branding, every major cloud provider sells exactly four kinds of building block: **compute** (something that runs your code), **network** (something that controls what can talk to what), **storage** (somewhere to keep data), and **IAM** (something that controls who or what can do what to which resource). This chapter builds the vendor-agnostic mental model for all four, and makes the case — with a concrete worked scenario — for why the fourth one, IAM, is the substrate the other three sit on, not just one item on the list.

---

## Part 1: Compute — Three Ways to Pay for Something to Run

### The same idea, three different operational burdens

Every form of cloud compute is fundamentally the same transaction: you pay for time or capacity on someone else's hardware so you don't have to own and run it yourself. What differs — and what actually matters when you're choosing between them — is how much *operational burden* you take on in exchange for how much *control* you get.

A **virtual machine (VM)** gives you the most control and the most burden. You get something that looks and acts like a real computer — you choose the OS, install whatever you want, and it keeps running until you stop it. But you also own everything that comes with that: patching the OS, scaling it yourself (or wiring up autoscaling infrastructure to do it for you), and monitoring its health, because nothing about a VM disappears or heals itself just because it's "in the cloud."

A **container** — Week 4 and 5's territory — gives you packaging and much faster scheduling than a VM: a container image bundles your application with everything it needs to run, and starting one takes seconds, not the minutes a VM boot can take. But a container by itself is not a complete answer — you still need something to decide where it runs, restart it when it crashes, and route traffic to it, which is exactly the job an orchestrator (Kubernetes, or a managed container service) does. Containers reduce *what* you operate; they don't eliminate the need for an operator.

A **serverless function** removes almost all of that operational burden — no server to patch, no orchestrator to run, the platform scales it for you automatically, sometimes down to zero. The trade is real constraints on what you can actually run: most serverless platforms cap how long a single invocation can run, cold starts add latency the first time (or after a period of inactivity), and functions are expected to be stateless — anything you need to persist has to live somewhere else, in storage designed for it.

<div class="what-is">
<span class="label">What is... a "pay for what you use" resource, precisely?</span>
Every compute option bills you differently, but the underlying idea is the same: you're renting capacity, not owning hardware. A VM bills for however long it's running, whether it's busy or idle. A container bills for the compute it's scheduled onto (often a VM underneath, managed for you). A serverless function typically bills per invocation and execution time — literally paying only for the milliseconds your code actually ran. The constraint tightens as the operational burden loosens: more control costs more attention; less attention costs more constraints on what you're allowed to run.
</div>

### GPU compute is its own category

GPU compute deserves a callout of its own, because it doesn't fit neatly into the VM/container/serverless spectrum — it's a distinct compute category with its own availability and quota constraints. Session 7.5 already covered why: GPU instances are scarcer, more expensive, and frequently subject to quota limits a provider won't lift on request alone, especially for the newest, most in-demand GPU generations. A team that assumes "we'll just spin up a few GPU instances when we need them" the way they'd spin up ordinary VMs is planning against a resource that doesn't behave like ordinary compute — availability itself is a constraint to design around, not just a cost line item.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Every compute option is "pay for time or capacity you use" — what differs is how much operational burden you take on for how much control you get.</li>
<li>VMs: most control, most burden (you patch, scale, and monitor it yourself). Containers: fast packaging and scheduling, but still need an orchestrator. Serverless: least burden, but constrained by execution time limits, cold starts, and statelessness.</li>
<li>GPU compute is its own category with its own scarcity and quota constraints — it doesn't behave like ordinary elastic compute, and availability itself has to be planned around.</li>
</ul>
</div>

---

## Part 2: Network — Controlling What Can Reach What

### The building blocks

Cloud networking has a small, consistent vocabulary across every provider. A **VPC** (virtual private cloud — or "virtual network," depending on the vendor) is an isolated virtual network you control, logically separated from every other customer's network even though it's running on the same shared physical infrastructure. A **subnet** divides a VPC into smaller ranges, and the most common split is **public vs. private**: a public subnet has a route to the internet (resources in it *can* have a public IP), a private subnet doesn't — nothing in it is directly reachable from the outside world at all. A **security group** (or firewall rule, depending on the vendor) controls what traffic is allowed in and out at the resource level — Session 7.1 already covered security groups from an IaC-drift angle (someone clicking open a port that should have been declared and reviewed); this session covers what they actually *are* architecturally: an allow-list of traffic, evaluated on every connection attempt. A **load balancer** distributes incoming traffic across multiple backend instances — Session 8.2's deployment strategies (blue-green, canary, rolling) all depend on *something* being able to shift traffic between old and new versions, and a load balancer (or an equivalent, like a service mesh) is almost always that something.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">network-shape.txt</span>
</div>
<pre><code>VPC (isolated virtual network)
 |
 +-- public subnet   (has a route to the internet)
 |     +-- load balancer  -- accepts inbound traffic, spreads it out
 |     +-- security group -- allow-list: which ports, from where
 |
 +-- private subnet  (no route to the internet at all)
       +-- app servers, databases -- reachable only from inside the VPC
       +-- security group -- allow-list: usually "only from the load balancer"</code></pre>
</div>

### The core idea: blast radius by design

Every one of these pieces exists to answer one question: **what can reach what, and by extension, what's the blast radius if any one thing is compromised?** A private subnet with no public IPs means an attacker can't reach anything in it directly from the internet at all — they'd need to already be inside the VPC first. A security group that only allows traffic from the load balancer, not from "anywhere," means even something inside the VPC can't reach a database directly unless it's explicitly allowed to. Network architecture, done well, is blast-radius design: every boundary you draw is a limit on how far a compromise anywhere can spread.

<div class="real-world">
<span class="label">Why this connects directly to deployment strategy and drift</span>
Session 8.2's canary and blue-green strategies are, mechanically, "reconfigure the load balancer to send some or all traffic to the new version" — without a load balancer (or something playing that role), there's no clean way to shift traffic gradually at all, only an all-or-nothing cutover. And Session 7.1's drift story — someone manually opening a security group rule that was never declared in code — is exactly why security groups belong in this session as an architectural concept, not just an IaC hygiene issue: an undeclared, undiscovered open port is a network boundary silently missing from the blast-radius design nobody knows is missing.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A VPC is an isolated virtual network; subnets divide it, typically into public (internet-routable) and private (not internet-routable).</li>
<li>Security groups are allow-lists controlling what traffic reaches a resource; load balancers distribute traffic and are what Session 8.2's deployment strategies actually shift traffic through.</li>
<li>Network architecture is fundamentally about controlling what can reach what — every boundary drawn is a deliberate limit on blast radius if something is compromised.</li>
</ul>
</div>

---

## Part 3: Storage — Different Trade-offs for Different Access Patterns

### Three kinds, three different jobs

**Block storage** is a raw, attached disk — fast, low-latency, and tied to exactly one instance at a time (a VM's root volume, or an extra volume mounted to it). It behaves like a local hard drive because, architecturally, that's what it's standing in for. **Object storage** (the S3-like model) is durable, cheap at scale, and accessed over HTTP rather than mounted as a filesystem — you put an object in with a key, you get it back with that key, and it doesn't care how many things read it concurrently. This makes it the natural home for model artifacts and datasets at the scale AI workloads operate at — many readers, no need for filesystem semantics, and durability guarantees that make "did we lose the weights" not a question you have to worry about. A **managed database** is structured and queryable, with its own durability and backup model layered on top — it's the right choice when you need to query, index, and transact against data, not just retrieve a blob by key.

<div class="what-is">
<span class="label">What is... the trade-off, precisely?</span>
The three storage types trade off differently on cost, durability, access pattern, and latency. Block storage is fast and low-latency but tied to one instance and generally more expensive per gigabyte — it's built for "one machine needs its own fast disk," not for sharing. Object storage is cheap and durable at scale but has higher per-request latency and no filesystem semantics — it's built for "many things need to read or write a blob by key," not for a database's query patterns. A managed database adds structure, indexing, and transactional guarantees on top of its own storage layer, at a cost in flexibility and often in price per gigabyte compared to object storage.
</div>

### The common real mistake

Picking the wrong storage type for a workload is one of the most common real mistakes in cloud architecture, and it usually looks the same way every time: someone reaches for block storage because it's fast and familiar (it behaves like a disk), for something that actually needs to be shared across many instances — a dataset multiple training jobs need to read concurrently, or model artifacts multiple serving instances need to load. Block storage's entire design assumes one attached instance; sharing it across many requires extra machinery (a shared filesystem layer) that object storage gives you for free by design, at a fraction of the operational complexity and often the cost.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Block storage: fast, low-latency, tied to one instance — like a local disk. Object storage: durable, cheap at scale, accessed over HTTP, naturally shareable — the default home for datasets and model artifacts. Managed databases: structured, queryable, with their own durability and backup model.</li>
<li>The three types trade off differently on cost, durability, access pattern, and latency — there's no universally "best" one, only the right one for a given access pattern.</li>
<li>Reaching for block storage because it's familiar, for a workload that needs sharing across many instances, is one of the most common real cloud-architecture mistakes.</li>
</ul>
</div>

---

## Part 4: IAM — The Substrate Everything Else Sits On

### Who — or what — can do what to which resource

**IAM (Identity and Access Management)** answers one question underneath every other cloud service: who or what can do what to which resource? "Who" isn't only a person — it's also a **service or machine identity**: a service account, an instance role, a workload identity, depending on the vendor's name for it. This distinction is critical for exactly the systems Week 8 built. A CI/CD pipeline or a GitOps agent (Session 8.3, 8.4) authenticates to a cloud account as a *machine*, not as a human typing a password — it's issued its own identity, with its own permissions, scoped to exactly what that pipeline needs to do (push an image, deploy a manifest) and nothing else. **The principle of least privilege** governs both kinds of identity the same way: grant exactly the permissions a person or a service needs to do its job, no more — not "grant broad access because it's easier to set up once and never think about again."

### Why IAM misconfiguration is the real root cause

Here's the point this chapter is built to make explicit: **a perfectly network-isolated, perfectly encrypted resource is still fully compromised if IAM grants broad access to it.** A private subnet with no public IP and a strict security group protects a resource from being reached *directly* from the outside — but IAM protects (or fails to protect) what that resource, or whatever's running on it, is *allowed to do* once something is running there at all, including after a compromise nobody network-level ever detects. If an EC2 instance has a role attached that can read every S3 bucket in the account, then compromising *that instance* — through an application vulnerability, a leaked credential, a supply-chain issue in a dependency, anything that gets an attacker code execution — gives the attacker everything that role can touch, regardless of how well the network around that instance was locked down. This is not a hypothetical: IAM misconfiguration, not network misconfiguration, is the actual root cause behind most headline cloud security breaches. The network breach that makes the news is usually the *symptom* — the actual failure is almost always an identity that had far more access than it needed.

<div class="real-world">
<span class="label">The team that locked down the network and left the door open anyway</span>
A team building an AI platform did the network side of security carefully: every compute instance sits in a private subnet with no public IP, security groups allow only the exact traffic each service needs, nothing is reachable directly from the internet except a single load balancer in front of the public API. By every network-level measure, this account looks well-defended. But every EC2 instance in the account — including a low-value internal batch-processing box nobody thought twice about — has the same broad IAM role attached, granting `s3:*` and `ec2:*` on every resource in the account, because early in the project "just attach the same permissive role everywhere" was faster than working out what each service actually needed, and nobody ever circled back. An attacker who compromises that one low-value instance — through an outdated dependency, not through any network path at all — inherits that role's credentials, and with them, read and write access to every S3 bucket in the account: the model-artifacts bucket, the customer-data bucket, everything. The network was never breached. It didn't need to be. The IAM role was the actual perimeter, and it had already granted the attacker everything the network was carefully built to keep out.
</div>

### Declare it, review it, drift-check it

Session 7.1 already made the case that infrastructure drift — someone clicking a change into existence outside of code — is dangerous precisely because it's undeclared and unreviewed. An overly broad IAM policy is exactly that kind of thing, and it deserves exactly that treatment: declared in code, reviewed like any other change, and checked for drift the same way a security group or a subnet configuration should be — not clicked into existence "to make development easier" and left there indefinitely, the way this scenario's `dev-convenience-role` was. IAM policy is infrastructure. Treating it as a quick console click instead of a reviewed, versioned artifact is how the scenario above happens in practice, not just in theory.

<details>
<summary>Go Deeper: if IAM matters this much, why do teams keep getting it wrong?</summary>
<p>
Mostly because IAM misconfiguration is invisible in a way network misconfiguration usually isn't. An open port that shouldn't be open often shows up in a routine scan, or gets flagged by a security tool designed specifically to look for exactly that. An overly broad IAM role, by contrast, does nothing observable at all until the moment something exploits it — there's no failed connection, no alert, no visible symptom, because from the cloud provider's perspective the role is functioning exactly as configured. It's also incremental: nobody sits down and deliberately grants "access to everything" — it accumulates one convenience shortcut at a time, each one individually reasonable-sounding ("just for now," "just for this one service," "we'll scope it down later"), until the accumulated policy is far broader than anyone intended and nobody remembers exactly why. The fix isn't a one-time cleanup — it's treating IAM policy the same way Session 7.1 argues infrastructure should be treated generally: declared, reviewed, and checked for drift continuously, not audited once and assumed fine forever after.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>IAM answers who or what can do what to which resource — "who" includes machine identities (service accounts, instance roles) that CI/CD and GitOps systems use to authenticate without a human's credentials.</li>
<li>The principle of least privilege applies to both human and machine identities equally: grant exactly what's needed, not broad access for convenience.</li>
<li>A perfectly network-isolated resource is still fully compromised if IAM grants it broad access — IAM misconfiguration, not network misconfiguration, is the actual root cause behind most headline cloud breaches.</li>
<li>An overly broad IAM policy should be declared, reviewed, and drift-checked like any other infrastructure — not clicked into existence and forgotten.</li>
</ul>
</div>

---

## Points to Remember

- **Every compute option is "pay for time or capacity you use"** — VMs trade the most control for the most operational burden, containers trade packaging and speed for still needing an orchestrator, serverless trades almost all operational burden for real constraints (execution limits, cold starts, statelessness). GPU compute is its own category with its own scarcity and quota constraints.
- **Network architecture is fundamentally about controlling what can reach what** — VPCs isolate, subnets divide (public vs. private), security groups allow-list traffic at the resource level, and load balancers distribute and shift traffic, which is what Session 8.2's deployment strategies actually operate on top of.
- **The three storage types trade off differently on cost, durability, access pattern, and latency** — block storage is fast but tied to one instance, object storage is durable and cheap at scale and the natural home for datasets and model artifacts, managed databases add structure and queryability. Picking the wrong one for the access pattern (block storage for something that needs sharing) is a common real mistake.
- **IAM answers who or what can do what to which resource**, covering both human identities and machine identities (service accounts, instance roles) — the latter is how CI/CD and GitOps systems authenticate without a human's credentials.
- **A perfectly network-isolated, perfectly encrypted resource is still fully compromised if IAM grants it broad access** — IAM misconfiguration, not network misconfiguration, is the actual root cause behind most headline cloud security breaches.
- **An overly broad IAM policy should be declared, reviewed, and drift-checked**, exactly like the infrastructure drift Session 7.1 covered — not clicked into existence "to make development easier" and left there.

---

## Quick Check: Fill in the Blanks

1. A __________ gives you the most control over compute and the most operational burden — you patch, scale, and monitor it yourself.
2. __________ compute removes almost all operational burden but constrains execution time, has cold starts, and expects statelessness.
3. A __________ divides a VPC, typically into a public one (routable to the internet) and a private one (not).
4. __________ storage is durable, cheap at scale, accessed over HTTP, and the natural home for model artifacts and datasets.
5. IAM covers both human identities and __________ identities — service accounts or instance roles that CI/CD and GitOps systems use to authenticate.
6. __________ misconfiguration, not network misconfiguration, is the actual root cause behind most headline cloud security breaches.

**Answers:** 1. VM (virtual machine) — 2. Serverless — 3. subnet — 4. Object — 5. machine (or service) — 6. IAM

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-09/session-9.1-quiz.md`](../../assessments/quizzes/week-09/session-9.1-quiz.md) · Answer key: [`assessments/answer-keys/week-09/session-9.1-quiz-answers.md`](../../assessments/answer-keys/week-09/session-9.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Compare a VM, a container, and a serverless function purely in terms of operational burden versus control. Where does GPU compute fit into that picture, and why doesn't it fit neatly?"*
2. *"What does a security group actually control, architecturally, and how does that connect to what a load balancer needs to exist for a canary or blue-green deployment to work at all?"*
3. *"A team wants to share a large dataset across ten training instances. Why is block storage the wrong default, and what should they use instead?"*
4. *"Explain the difference between a human identity and a machine identity in IAM, and why that distinction matters specifically for how a CI/CD pipeline authenticates to a cloud account."*
5. *"Why is IAM misconfiguration, not network misconfiguration, the more common actual root cause behind cloud security breaches? Walk through a concrete scenario where a perfectly isolated network still gets breached."*

---

## Core path — guided activity

**Build an IAM policy blast-radius analyzer.** You'll write a small Python script that takes a JSON description of an account's IAM roles and the resources they're attached to (`iam_landscape.json`) and implements three functions: one that flags overly broad grants (wildcard actions, wildcard resource scopes), one that finds which of those overly broad roles are attached to publicly reachable resources, and one that computes — transitively, through shared roles — which other resources a compromise of any one given resource could reach. Full instructions: [`codebase/exercises/week-09/session-9.1/`](../../codebase/exercises/week-09/session-9.1/).

## Pro path — extended challenge

You'll design the **account and IAM boundary structure** that should replace a company's current single-account, single-broad-role setup for their AI platform — deciding which resources need isolation from which others, and justifying every boundary you draw. Full instructions: [`chapters/session-9-1-cloud-architecture-fundamentals/project/index.html`](../../chapters/session-9-1-cloud-architecture-fundamentals/project/index.html).

## What's next

Session 9.2 — **Landing Zones & Account Structure** — takes this session's four building blocks and asks the next question: once you know what compute, network, storage, and IAM actually are, how do you organize them across multiple accounts and environments from day one, so that the blast-radius boundaries this session argued for are the *default* shape of the account, not something bolted on after an incident.
