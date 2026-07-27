# Session 7.1: Why Infrastructure as Code

**Week:** 7 — Infrastructure as Code
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Every week so far has assumed infrastructure that already exists — a Kubernetes cluster to deploy into, a registry to push images to, a CI runner to execute a pipeline. This chapter is about the layer underneath all of that: how the cluster, the network, the GPU node pool, and the storage bucket actually came to exist in the first place, and whether anyone besides "whoever clicked the buttons that day" can tell you why they look the way they do.

Most teams' infrastructure starts life the same way: someone opens a cloud console, clicks through a wizard, and a VPC or a GPU node pool or a security group appears. That's **click-ops**, and it works fine for exactly as long as nobody else ever needs to know precisely what was clicked, in what order, with what values — which is to say, it works fine right up until it doesn't. The moment a second engineer needs to reproduce that environment, or the console shows something nobody remembers approving, or an auditor asks "why does this security group allow traffic from anywhere," click-ops stops being a shortcut and starts being a liability with no paper trail.

**Infrastructure as Code (IaC)** is the industry's answer: describe infrastructure in files, checked into version control, and use a tool to make reality match those files. This chapter makes the case for *why* before Session 7.2 hands you Terraform, the tool most teams actually use to do it. The case matters more, not less, for AI infrastructure specifically — GPU quota is slow and expensive to get, GPU-adjacent network and security configuration is exactly the kind of thing that's dangerous to get wrong silently, and cost attribution across teams sharing expensive hardware only works if the tagging that makes it possible is applied consistently, every time, which a human clicking a console repeatedly does not reliably do.

---

## Part 1: Click-Ops, Configuration Drift, and "It Works on My Cloud Console"

### What click-ops actually costs you

**Click-ops** — manually configuring infrastructure through a cloud provider's web console — isn't wrong because it's slow (though it often is). It's risky because it leaves no durable record of *what was configured, why, and by whom*. Six months after someone opens three inbound ports on a security group "just to test something quickly," nothing in the console distinguishes that change from every other rule that's been there since day one. There's no diff, no commit message, no reviewer who looked at it and said "wait, why does this need port 22 open to the world" — just a security group that currently looks the way it looks, with its history erased the moment the click happened.

This is the deeper problem underneath "it's slow": **click-ops produces infrastructure with no source of truth other than the infrastructure itself.** Ask "what is our production network supposed to look like" and the honest answer, under click-ops, is "whatever's currently in the console" — which is not a specification, it's an observation. A specification can be reviewed before it takes effect. An observation can only be inspected after the fact, once it's already real.

### Configuration drift, defined precisely

**Configuration drift** is what happens when the infrastructure that actually exists diverges from whatever anyone believes or intended it to be — one more manual tweak here, one emergency console fix there, each individually reasonable, until the real state and the documented (or remembered) state have quietly stopped matching. Drift isn't a single dramatic event; it's the accumulation of small, individually-justified, unrecorded changes.

<!-- HTML: what-is box -->
**What is... drift, precisely?** Drift is the *gap* between **declared state** (what a specification says should exist) and **observed state** (what actually exists right now, as reported by the live system). Where there's no declared state at all — pure click-ops — there's technically no drift, because there's nothing to diverge from; but there's also no way to answer "is this correct?" except by staring at the console and hoping it matches somebody's mental model. Drift, in the meaningful sense this chapter cares about, only becomes *detectable* once something has written down what infrastructure is supposed to look like — which is precisely what IaC gives you, and precisely what this session's exercise has you build a small detector for.

### Why drift is especially dangerous around GPU quota and network configuration

Two categories of drift deserve special attention in an AI infrastructure context, because the blast radius when they go unnoticed is unusually large:

- **GPU quota drift.** GPU quota — how many A100s or H100s your account is allowed to provision in a region — is typically requested through a slow, sometimes manual, cloud-provider approval process, and it is expensive capacity once granted. If the *declared* quota (what your team's plan says you're supposed to have, and is paying for) and the *observed* quota (what the cloud provider's console actually shows right now) drift apart — someone requested more on the side for a one-off experiment, or a request that was supposed to be temporary never got reverted — nobody notices until a training job that depends on that capacity either can't get scheduled or unexpectedly can, at a cost nobody budgeted for.
- **Network and security-group drift.** A security group opened "temporarily" to debug a connectivity issue, and never closed, is one of the most common real-world drift stories in every cloud environment — and for a GPU cluster carrying proprietary model weights or sensitive training data, an over-permissive security group sitting unnoticed is a materially worse outcome than the equivalent drift on a stateless web tier. The danger isn't hypothetical: the whole reason it's dangerous is that nothing about a console screenshot tells you which rule was reviewed and intended, and which one was a quick unreviewed patch six months ago that nobody remembered to revert.

<div class="real-world">
<span class="label">"It works on my cloud console"</span>
This chapter's title anti-pattern is a direct descendant of "it works on my machine" from Week 1 — same disease, different layer. An engineer configures something by hand in their own sandbox account, it works, and the configuration that made it work exists nowhere except that one console session. Nobody else can reproduce it exactly, because "exactly" was never written down anywhere — it was a sequence of clicks, not a specification. The fix is also the same shape as it was in Week 1: stop trusting a machine's (or a console's) current state as the source of truth, and start trusting a file that's checked into version control instead.
</div>

<!-- HTML: quick-recap -->
**Quick recap — Part 1:**
- Click-ops produces infrastructure with no durable record of what was configured, why, or by whom — the console shows current state, not intent or history.
- Configuration drift is the gap between declared state (a specification) and observed state (what's actually live) — and with no declared state at all, there's nothing to detect drift against.
- GPU quota drift and network/security-group drift are unusually dangerous in AI infrastructure: quota is slow and expensive to get right, and an unnoticed over-permissive network rule around sensitive models or data is a materially worse outcome than the same drift on a stateless web tier.

---

## Part 2: What Infrastructure as Code Actually Buys You

Writing infrastructure down as code isn't a stylistic preference — it buys four concrete things click-ops structurally cannot give you.

1. **Reproducibility.** A file that declares "this VPC, these subnets, this GPU node pool, these exact tags" can be applied against a brand-new account and produce the same result every time, byte-for-byte in terms of configuration. Click-ops can be *repeated* by a careful, patient human following a runbook, but it cannot be *reproduced* with certainty — humans are not deterministic, and a runbook is a description of code that was never actually written as code.
2. **Code review for infrastructure.** The moment infrastructure is a text file, every other Week 3 habit becomes available for free: a pull request, a diff a reviewer can actually read line by line, a required approval before the change takes effect. "Why does this security group allow 0.0.0.0/0" becomes a comment on a diff, asked *before* the change merges — not a forensic question asked six months after the fact, if anyone thinks to ask it at all.
3. **A single source of truth.** With IaC, the honest answer to "what is our infrastructure supposed to look like" is a specific commit in a specific repository, not "whatever's currently in the console, hopefully." Anyone can read the same files and get the same answer, without needing console access, without needing to ask the one person who remembers.
4. **Disaster recovery that doesn't depend on memory.** If a region goes down, an account gets compromised, or infrastructure simply needs to be torn down and rebuilt, IaC turns "does anyone remember exactly how we set this up" into "run apply against the same files, in a new account." That's the difference between disaster recovery being a documented, rehearsable procedure and it being an act of archaeology performed under pressure by whoever's on call.

<div class="what-is">
<span class="label">What is... a "single source of truth," precisely?</span>
It means there's exactly one place anyone — an engineer, an auditor, a new hire, a disaster-recovery process — goes to find out what infrastructure is supposed to exist: the IaC repository. Not the console (which shows current, possibly-drifted reality), not a wiki page (which goes stale the moment nobody updates it), not a person's memory (which is unavailable the moment that person is on vacation, or has left). The repository is authoritative precisely because it's also the *only* thing capable of actually producing the infrastructure — a config that's out of date will fail loudly (drift is detectable) rather than silently being "sort of right, probably."
</div>

<!-- HTML: quick-recap -->
**Quick recap — Part 2:**
- IaC buys reproducibility (deterministic, repeatable, not dependent on a careful human), code review for infrastructure changes (a diff, before it takes effect), a single source of truth (one place to look, not "whatever the console says"), and disaster recovery that's a rehearsable procedure instead of an act of memory.
- A single source of truth is authoritative specifically because it's also the thing capable of *producing* the infrastructure — unlike a wiki page or a person's memory, it can't silently drift out of relevance without that drift becoming detectable.

---

## Part 3: Declarative vs. Imperative IaC

There are two fundamentally different ways to write infrastructure down, and the distinction matters for everything that follows in Week 7.

**Imperative IaC** is a script: a sequence of steps that says *how* to get from nothing to the desired infrastructure — "create a VPC, then create two subnets inside it, then create a security group, then attach it." Run the same script twice and you'll likely get an error the second time (the VPC already exists) or, worse, a duplicate. An imperative script describes a *path*, not a *destination* — it knows nothing about what currently exists; it just executes steps in order and trusts that nothing has changed since the last run.

**Declarative IaC** is a specification: a description of the *desired end state* — "there should exist a VPC with these two subnets and this security group" — with no steps at all. A declarative tool's job is to compare that desired state against whatever currently exists and figure out, on its own, exactly what needs to change to reconcile the two — create what's missing, update what differs, leave alone what already matches. Run the same declarative configuration twice against infrastructure that hasn't changed, and the second run does nothing at all, because nothing needs to change. This property — running the same configuration repeatedly always converges to the same result — is called **idempotency**, and it's the single most important property a declarative IaC tool has that click-ops and imperative scripts both lack.

<!-- HTML: code-window -->
```
IMPERATIVE (a script of steps):
  1. aws ec2 create-vpc --cidr-block 10.0.0.0/16
  2. aws ec2 create-subnet --vpc-id <output of step 1> --cidr-block 10.0.1.0/24
  3. aws ec2 create-security-group --vpc-id <output of step 1> ...
  -- run this twice: step 1 either errors ("VPC already exists" if you
     tracked the ID) or silently creates a SECOND, duplicate VPC (if you
     didn't) -- the script has no memory of what it already did.

DECLARATIVE (a specification of desired end state):
  resource "vpc" "main"        { cidr_block = "10.0.0.0/16" }
  resource "subnet" "app"      { vpc = main, cidr_block = "10.0.1.0/24" }
  resource "security_group" "sg" { vpc = main, ... }
  -- run this twice: the tool checks what already exists, sees the VPC,
     subnet, and security group all already match, and does NOTHING on
     the second run. That's idempotency.
```

This is exactly why Terraform (Session 7.2), and most modern IaC tools, are declarative rather than imperative: idempotency means you can run the same configuration as many times as you want — after a failed run, after a teammate's laptop died mid-apply, as a scheduled nightly check — and trust that it converges to the same correct state every time, rather than accumulating duplicate resources or erroring out on things that already exist.

<div class="quick-recap">
<span class="label">Quick recap</span>
- Imperative IaC is a sequence of steps describing *how* to get somewhere; declarative IaC is a specification of the desired end state, leaving *how* to the tool.
- Idempotency — running the same configuration repeatedly always converges to the same result — is the property declarative tools have and imperative scripts structurally lack.
- This is exactly why Terraform and most modern IaC tools are declarative: idempotency makes re-running safe by default, which matters enormously once infrastructure changes are routine rather than rare.
</div>

---

## Part 4: Why This Matters More for AI Infrastructure

Everything above applies to any infrastructure, but three things about AI infrastructure specifically raise the stakes on getting IaC right rather than leaning on click-ops:

- **GPU quota requests are slow and expensive to get, which makes drift around them costly in both directions.** Requesting more GPU quota from a cloud provider can take days, involves a real approval process, and once granted represents real, expensive capacity your organization is paying for whether it's used or not. If declared and observed quota drift apart — some was requested outside the normal process, or a temporary bump never got reverted — you either discover it as a training job failing to schedule against capacity you thought you had, or as a bill reflecting capacity nobody remembers approving. IaC makes the *declared* quota request itself reviewable code, so a request for +16 A100s shows up as a diff someone actually looks at before it's submitted, not a console action nobody else sees.
- **Cost attribution across teams sharing expensive hardware only works if tagging is applied consistently, every single time.** A shared GPU cluster serving multiple teams needs every resource tagged with who owns it and which cost center pays for it, or the monthly bill becomes an unattributable lump sum nobody can allocate fairly. A human clicking through a console, launching resource after resource, will eventually forget a tag, misspell a cost-center code, or copy an old tag forward without updating it — not out of carelessness, but because repetitive manual work reliably drifts over time. Codifying the tagging *process itself* as code — every GPU node pool, every bucket, every security group created through the same reviewed template with the same required tag fields — is what makes cost attribution actually enforceable instead of aspirational.
- **The blast radius of a silent mistake is larger.** A misconfigured security group on a stateless web tier is bad. A misconfigured security group or an unnoticed quota change on a cluster holding proprietary model weights, training data, or serving traffic for a paying customer is a materially bigger problem, discovered later, at higher cost. IaC doesn't make mistakes impossible — it makes them visible in a diff before they take effect, and detectable afterward by comparing declared state against observed state, instead of only discoverable by accident.

<details>
<!-- HTML: go-deeper details -->
<summary>Go Deeper: if IaC is clearly better, why does click-ops persist anywhere?</summary>

Click-ops isn't irrational — it's fast for a true one-off, and it has zero setup cost: no repository, no tool to learn, no review process to wait on. For a genuine, one-time, throwaway sandbox experiment that will be torn down in an hour and never touched again, the overhead of writing a Terraform configuration can legitimately exceed the value of having one. The mistake isn't using the console at all — it's using the console for anything that's going to persist, going to be reproduced, or going to matter to anyone besides the person who clicked it. The practical rule most teams converge on: click-ops is fine for throwaway exploration; anything that survives past that exploration — anything another engineer will need to reproduce, anything an auditor might ask about, anything that costs real money on an ongoing basis — gets codified before it's considered "real" infrastructure.
</details>

<!-- HTML: quick-recap -->
**Quick recap — Part 4:**
- GPU quota is slow and expensive to acquire; drift between declared and observed quota costs you either a scheduling failure or an unbudgeted bill, and IaC makes the request itself a reviewable diff.
- Cost attribution across teams sharing GPU hardware only works if tagging is applied consistently — codifying the tagging process as code is what makes that enforceable instead of aspirational.
- The blast radius of an unnoticed misconfiguration is larger around proprietary models, training data, and paying-customer serving traffic than around a stateless web tier — IaC doesn't prevent mistakes, but it makes them visible before and after they happen instead of only discoverable by accident.

---

## A Worked Scenario: The Security Group Nobody Remembers Opening

A platform team maintains a `declared_infra.json` file describing every resource their GPU platform depends on: a GPU node pool, a security group for model-serving traffic, a GPU quota request, an artifact storage bucket, and a monitoring alarm — each with explicit tags for `team`, `cost-center`, and `env`. A monthly drift check compares that file against `observed_state.json` — a snapshot of what the cloud provider's API actually reports right now.

The report comes back with several findings, and each one tells a different story:

1. **The GPU node pool's `count` changed from 4 to 6, and its `cost-center` tag disappeared.** Someone scaled the pool up directly in the console during an incident, and either the console flow doesn't carry tags forward on a resize or whoever did it didn't think to re-apply them. The capacity change might well be legitimate — but it's now unattributable to a cost center, and nobody reviewed it.
2. **The model-serving security group gained port 22 and the CIDR `0.0.0.0/0`.** Someone opened SSH to the world, almost certainly "to debug something quickly," and never closed it back up. This is exactly the dangerous-drift story Part 1 warned about — sitting there, unreviewed, for however long it's been since it happened.
3. **The artifact bucket's `public_read` flipped from `false` to `true`, and its `cost-center` tag disappeared too.** A model-artifacts bucket that's supposed to be private is now publicly readable — the single most consequential finding in the whole report, and one a human eyeballing a console once a month, rather than diffing against a declared spec every time, could easily miss entirely.
4. **The `alarm-gpu-utilization` monitoring alarm is declared but missing from observed state.** Someone deleted a monitoring alarm, deliberately or accidentally, and nobody would know unless something eventually goes wrong loudly enough to notice its absence.
5. **A new resource, `snapshot-debug-vol`, exists in observed state with no tags at all and no corresponding entry in `declared_infra.json`.** Somebody created a debug volume directly in the console, it's untagged, and it isn't going anywhere unless someone finds it — exactly the kind of resource that quietly accumulates cost with no owner anyone can identify.

<div class="real-world">
<span class="label">Core path vs. Pro path in this session</span>
The Core-path takeaway: infrastructure that lives only in a cloud console has no durable record of what was configured or why, drift is the gap between what's declared and what's actually live, and IaC's reproducibility, code review, single source of truth, and disaster-recovery benefits all follow directly from writing infrastructure down as reviewable, versioned code instead. The Pro-path judgment: not every finding in a drift report carries equal weight — a missing tag is an attribution problem, a wide-open security group or a flipped `public_read` flag is a security incident, and designing a drift-detection policy means deciding, in advance, which categories of drift page someone immediately versus which get bundled into a weekly review, a distinction this session's Pro-path project asks you to reason through directly.
</div>

---

## Points to Remember

- **Click-ops produces infrastructure with no durable record of what was configured, why, or by whom** — the console shows current state, not intent, review history, or a specification anyone can read without console access.
- **Configuration drift is the gap between declared state (a specification) and observed state (what's actually live)** — with no declared state at all, there's nothing to detect drift against, only a console to stare at and hope it matches somebody's memory.
- **IaC buys four concrete things click-ops structurally cannot:** reproducibility, code review for infrastructure changes before they take effect, a single source of truth, and disaster recovery that's a rehearsable procedure instead of an act of memory under pressure.
- **Declarative IaC describes desired end state and leaves "how" to the tool; imperative IaC is a sequence of steps** that has no memory of what it already did — this is why declarative tools are idempotent (safe to re-run) and imperative scripts generally aren't.
- **Idempotency — running the same configuration repeatedly always converges to the same result** — is the property that makes re-running infrastructure code safe by default, after a failure, a partial apply, or as a routine scheduled check.
- **GPU quota drift and network/security drift carry outsized risk in AI infrastructure:** quota is slow and expensive to acquire, and an unnoticed misconfiguration around proprietary models or training data is a materially worse outcome than the same drift on a stateless web tier.
- **Cost attribution across teams sharing GPU hardware only works if tagging is codified as a process**, applied identically every time a resource is created — not left to a human remembering to tag it correctly, repeatedly, forever.

---

## Quick Check: Fill in the Blanks

1. __________ — manually configuring infrastructure through a cloud provider's web console — leaves no durable record of what was configured, why, or by whom.
2. Configuration __________ is the gap between declared state (a specification) and observed state (what actually exists right now).
3. IaC turns "what is our infrastructure supposed to look like" into a specific commit in a repository — a single __________ __ __________ everyone can read the same way.
4. __________ IaC describes the desired end state and lets the tool figure out how to get there; __________ IaC is a sequence of steps with no memory of what it already did.
5. __________ is the property that lets you run the same declarative configuration repeatedly and always converge to the same correct result.
6. GPU __________ requests are slow, expensive, and require real approval — which is exactly why drift around them is costly in both directions: unbudgeted cost, or a training job that can't get scheduled.

**Answers:** 1. Click-ops — 2. drift — 3. source of truth — 4. Declarative / imperative — 5. Idempotency — 6. quota

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.1-quiz.md`](../../assessments/quizzes/week-07/session-7.1-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.1-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"What's actually wrong with click-ops, beyond it being slower than writing code? Why is 'it works, I clicked it, and it's still there' not good enough?"*
2. *"Define configuration drift precisely, and explain why you can't meaningfully detect drift in an environment that's pure click-ops."*
3. *"Explain the difference between declarative and imperative infrastructure as code, and why idempotency is the property that actually matters."*
4. *"Why does configuration drift carry more risk for GPU infrastructure specifically than for a typical stateless web service?"*
5. *"A teammate says 'we don't need IaC, we just need better documentation of what we click.' What's the flaw in that argument?"*

---

## Core path — guided activity

**Build a drift detector.** You'll write a small Python script that compares a `declared_infra.json` file (what infrastructure is supposed to look like) against an `observed_state.json` file (a snapshot of what actually exists) and reports every resource that was added, removed, or modified — conceptually the same comparison a `terraform plan` performs, without needing a real cloud account or Terraform installed. Full instructions: [`codebase/exercises/week-07/session-7.1/`](../../codebase/exercises/week-07/session-7.1/).

## Pro path — extended challenge

You'll design a **drift-detection and alerting policy for a shared GPU-cluster configuration** — deciding which categories of drift (a missing cost-center tag vs. a security group opened to the world vs. a flipped `public_read` flag) should page someone immediately, which should land in a weekly review, and how to justify that line to a team that shares expensive, sensitive infrastructure across multiple tenants. Full instructions: [`chapters/session-7-1-why-infrastructure-as-code/project/index.html`](../../chapters/session-7-1-why-infrastructure-as-code/project/index.html).

## What's next

Session 7.2 — **Terraform Fundamentals** — takes everything this chapter argued for in the abstract and hands you the tool most teams actually use to do it: providers, resources, and the `init` / `plan` / `apply` / `destroy` workflow that turns "declare desired state" into something you can run against a real cloud account.
