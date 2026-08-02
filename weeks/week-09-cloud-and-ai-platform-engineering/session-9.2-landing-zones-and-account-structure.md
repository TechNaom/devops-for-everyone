# Session 9.2: Landing Zones & Account Structure

**Week:** 9 — Cloud & AI Platform Engineering
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 7.1 made the case for treating infrastructure as reviewable, versioned code instead of whatever a human clicked into existence. Everything in that argument — a single source of truth, code review before a change takes effect, reproducibility, drift you can actually detect — was scoped to *one team's* resources: a VPC, a GPU node pool, a security group. This chapter asks the same question one level up: who decides how the cloud *accounts themselves* are structured, and what happens when nobody does?

The default failure mode isn't one giant account descending into chaos on day one — it's slower and quieter than that. A company starts with one cloud account because that's what the first engineer set up. It works fine for a while. Then a second team joins, and a third, and by the time there are fifteen teams sharing one account, nobody can answer "whose resource is this," a compromised credential from a low-stakes internal tool has a theoretical path to production data, and the monthly bill is an unattributable lump sum. None of that required a single bad decision — it's what happens by default when account structure is never deliberately designed, the same way configuration drift is what happens by default when infrastructure is never declared. This chapter is about designing that structure on purpose, before fifteen teams are sharing an account nobody meant to share.

---

## Part 1: What a Landing Zone Actually Is

### The blank-account problem

Every new cloud account starts empty. No IAM guardrails, no logging, no network topology — just a login and a bill waiting to start. If every team that needs a new account has to personally re-derive "how do we set up logging correctly," "what IAM policy keeps this reasonably locked down," and "how does this account's network reach the rest of the company," you get exactly what Session 7.1 warned about with click-ops, except now it's happening at the account level instead of the resource level: fifteen slightly different, mostly-copied answers to the same questions, several of them subtly wrong, discovered only after an incident.

A **landing zone** is the fix: a pre-built, opinionated baseline environment — accounts, IAM guardrails, network topology, centralized logging — that new workloads get provisioned *into*, instead of every team starting from a blank account and re-deriving security basics from scratch. "Give a team a new account" through a landing zone should mean the account arrives already wired into central logging, already carrying the org's baseline IAM guardrails, already reachable through the org's network topology — not a blank slate the team has to configure correctly themselves, alone, under time pressure.

<div class="what-is">
<span class="label">What is... a landing zone, precisely?</span>
A landing zone is the multi-account equivalent of Session 7.1's declared infrastructure — except what's being declared isn't one team's VPC, it's the organization's account structure itself: which accounts exist, which guardrails every account in a given category must satisfy, how accounts reach the shared network, and where every account's logs centrally land. Like any other infrastructure, a landing zone is itself <strong>infrastructure as code</strong> — versioned, reviewable, reproducible — applied one layer up, to the org's account boundaries, not to a single team's resources inside one of them.
</div>

### A landing zone is IaC applied to the org, not to a team

This point is easy to say and easy to under-appreciate: a landing zone isn't a separate discipline from what Week 7 already taught. It's the exact same argument — declared state beats click-ops, reproducibility beats "ask the one person who remembers," a diff beats a forensic question asked six months later — applied to a different scope. Session 7.1 asked "what does this VPC look like, and can we reproduce it." A landing zone asks "what does *every* account in this org look like by default, and can we reproduce *that*." If the org's account structure lives only in the memory of whoever set up the first few accounts, it has exactly the same failure mode click-ops has for a single VPC — except the blast radius, as Part 2 argues, is the size of an entire team's infrastructure instead of one resource.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A blank new cloud account has no guardrails at all — every team re-deriving logging, IAM, and network setup independently produces fifteen slightly different, mostly-wrong answers to the same questions, the account-level version of click-ops.</li>
<li>A landing zone is a pre-built, opinionated baseline — accounts, IAM guardrails, network topology, centralized logging — that new workloads get provisioned into instead of starting from a blank account.</li>
<li>A landing zone is itself infrastructure as code, applied one layer up: to the organization's account structure, not to one team's resources inside a single account.</li>
</ul>
</div>

---

## Part 2: Why Not One Giant Shared Account

If a landing zone is going to define multiple accounts with guardrails, the obvious question is why not skip the complexity and put everything in one account with careful IAM policies. Three concrete reasons say no.

### Reason 1: Blast radius containment

An account boundary is a structurally harder security boundary than an IAM policy boundary within one account. If Team A's credentials are compromised inside Team A's own account, the blast radius stops at that account's edge — Team A's compromised credential structurally *cannot* reach Team B's resources at all, because there is no cross-account trust relationship granting it access. Compare that to a shared account where Team A and Team B's resources coexist behind IAM policies: a misconfigured or overly broad policy *could*, in principle, let a compromised credential from Team A's corner reach Team B's resources. The account boundary doesn't rely on every policy being written correctly forever — it's a hard line by construction. An IAM policy boundary relies on every policy staying correct, which is exactly the kind of thing that erodes over time the same way any other unreviewed configuration erodes.

### Reason 2: Billing and cost attribution

A per-account cost report is unambiguous — every dollar spent in Team A's account is Team A's spend, full stop, no interpretation required. A shared account's bill requires tagging discipline to attribute costs at all, and Session 7.1 already made the case for exactly why tagging discipline is the thing that erodes under click-ops: a human clicking through a console repeatedly will eventually forget a tag, copy an old one forward without updating it, or launch something quickly during an incident with no tag at all. Account boundaries don't require anyone to remember anything — the account *is* the cost boundary, enforced by the cloud provider's own billing system, not by a tagging convention someone has to maintain by hand forever.

### Reason 3: Compliance and control isolation

A production account can enforce controls that would be painfully slow to also apply to a dev or sandbox account: mandatory MFA on every action, no direct console access at all (everything goes through a reviewed pipeline), a required change-approval step before anything ships. Bundling production and sandbox into one account forces an uncomfortable choice — either the sandbox inherits production's friction (an engineer needs a change-approval ticket to spin up a five-minute experiment), or production inherits the sandbox's laxness (anyone can click around in the console that also happens to serve real users). Separate accounts let each environment carry exactly the controls it needs, with production's friction actually buying safety instead of being a tax the whole org pays for one environment's requirements.

<div class="real-world">
<span class="label">The same misconfiguration, two different outcomes</span>
Picture the same IAM mistake — a policy that's broader than intended, attached during a rushed Friday deploy — happening in two different setups. In a shared account, that overly broad policy can, in principle, reach every other team's resources sharing the account, because nothing at the account layer stops it; whether it actually does damage depends entirely on how carefully every other team's own resource-level policies were written, which is exactly the kind of thing that's hard to verify in aggregate across fifteen teams. In a properly separated landing zone, the same mistake is contained to the one account it happened in — a real problem for that team, but structurally incapable of reaching a different team's production data, because there's no cross-account trust path for it to travel across. The account boundary did the job a dozen individually-correct IAM policies would otherwise have had to do perfectly, forever.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Blast radius: an account boundary is structurally harder to cross than an IAM policy boundary — a compromised credential in one account cannot reach another account's resources at all, versus a shared account where a misconfigured policy theoretically could.</li>
<li>Billing: a per-account cost report is unambiguous by construction; a shared account's bill depends on tagging discipline, which is exactly the discipline that erodes under click-ops.</li>
<li>Compliance: a production account can enforce controls (mandatory MFA, no direct console access, required approval) that would be painfully slow to also force onto a dev or sandbox account sharing the same account boundary.</li>
</ul>
</div>

---

## Part 3: Multi-Account Patterns

Once the decision is "multiple accounts, not one," three patterns show up in almost every real landing zone.

### Organizational Units (OUs)

An org root account sits at the top, and every other account is grouped into **Organizational Units** by function or environment — an OU for "Production," an OU for "Sandbox," an OU for "Shared Services," possibly further nested by team or business unit. Guardrails attach to the OU, not to individual accounts one at a time: every account dropped into the "Production" OU automatically inherits that OU's required controls, and every account in "Sandbox" inherits a much lighter set. This is what makes the landing zone reusable rather than a one-time setup — a new production account doesn't need someone to remember and manually apply every production-grade control; it needs to be placed in the Production OU, and the OU's policy does the rest.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">ou-structure.txt</span>
</div>
<pre><code>Org Root
├── OU: Production
│   ├── account: payments-prod
│   ├── account: api-prod
│   └── (guardrails: MFA required, no direct console access, change-approval required)
├── OU: Sandbox
│   ├── account: team-a-sandbox
│   ├── account: team-b-sandbox
│   └── (guardrails: cost alarms only, broad self-service access)
└── OU: Shared Services
    ├── account: shared-networking-hub
    ├── account: shared-logging
    └── (guardrails: tightly restricted, few teams need direct access)</code></pre>
</div>

### Hub-and-spoke networking

Rather than every team's account independently managing its own DNS, centralized logging pipeline, and network egress/ingress, a shared **hub** account holds all of that centrally, and individual team **spoke** accounts connect back to the hub instead of each reinventing it. A spoke account doesn't need its own path to the public internet configured from scratch, its own DNS zone management, or its own log-aggregation pipeline — it connects to the hub, and the hub's already-reviewed, already-correct configuration does the work every spoke would otherwise have had to duplicate. This is the same "solve it once, correctly, instead of forty times, slightly wrong" argument Session 9.3 makes about platform engineering generally — hub-and-spoke is that argument applied specifically to network topology.

### Account vending

**Account vending** is self-service, policy-guardrailed account creation: a team requests a new account through a pipeline, and that pipeline automatically applies the landing zone's baseline guardrails — the right OU placement, the right IAM boundaries, the right connection back to the hub — rather than a human manually configuring a new account's IAM, network, and logging from memory each time. This is exactly the click-ops failure mode from Session 7.1, applied one layer up: a human manually setting up a new account's guardrails from memory is no more reliable than a human manually clicking through a VPC's security group rules, and it fails the same way — inconsistently, with no durable record of what was configured or why, discovered only when something's missing.

<div class="what-is">
<span class="label">What is... account vending, precisely?</span>
Account vending turns "create a new account with the correct guardrails" from a manual runbook a human executes from memory into a reviewable, automated pipeline — the account-structure equivalent of Session 7.1's declarative IaC turning "configure this VPC" from a sequence of console clicks into a file a tool applies consistently every time. The account that comes out the other end of a vending pipeline is guaranteed to have the guardrails the landing zone defines, the same way a Terraform apply is guaranteed to produce the resources the configuration declares — not "probably has them, if whoever set it up remembered everything."
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Organizational Units group accounts by function or environment (Production, Sandbox, Shared Services) — guardrails attach to the OU, and every account placed in it inherits them automatically.</li>
<li>Hub-and-spoke networking centralizes DNS, logging, and network egress/ingress in a shared hub account, with spoke accounts connecting back instead of each independently reinventing the same setup.</li>
<li>Account vending is self-service, guardrail-enforced account creation through a pipeline — the account-level version of Session 7.1's click-ops-to-IaC argument, turning a manual runbook into a reviewable, automated, consistent process.</li>
</ul>
</div>

---

## Part 4: Why This Matters More for AI Infrastructure

Two things about AI infrastructure specifically raise the stakes on getting landing zones right.

- **GPU quota often needs to be pooled to be usable at all.** An individual team's GPU quota allocation might be too small to run a real training job on its own — a handful of GPUs sitting idle in one team's account most of the time is much less useful than the same GPUs available in a shared pool multiple teams can burst into when they actually need a training run. A shared "GPU training" account or OU exists specifically to make pooling possible: quota that's fragmented across fifteen small per-team allocations is quota that's mostly unusable for anything beyond a toy experiment, while the same quota pooled in one place can actually run something real, on a schedule teams coordinate around.
- **"Shadow AI" is a landing-zone governance failure, not a technology failure.** A team spinning up an unauthorized personal cloud account to get GPU access faster than the official account-vending process allows isn't a security team failing to build the right guardrails — the guardrails may be perfectly designed. It's the *self-service path to get resources legitimately* being slower than the path around it. Nobody bypasses a fast, sanctioned process; they bypass a slow one. The fix isn't a stricter guardrail nobody's circumventing anyway — it's making the sanctioned path fast enough that going around it stops being the path of least resistance.

<div class="real-world">
<span class="label">The Personal-Card GPU Account</span>
A team's official GPU-quota request takes three weeks of approval — a form, a review, a capacity check, a sign-off from a director who's traveling. The team has a demo in five days. A manager, under real pressure and out of patience with the process, spins up a brand-new cloud account billed to a personal credit card, gets GPU capacity approved same-day because it's a fresh account with no quota history to review, and the demo ships on time. That account sits entirely outside the landing zone: no centralized logging, no network isolation tying it back to the hub, none of the org's IAM guardrails, because it was never vended through the process that would have applied any of them. Nobody in security even knows the account exists until the credit card bill shows up on an expense report — at which point the honest question isn't "how did this happen," it's "how many other teams did exactly the same thing, quietly, and just haven't been caught yet." The guardrails were never actually tested here, because the workload that needed them was never inside them in the first place.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>GPU quota fragmented across many small per-team allocations is often unusable for real training runs — a shared pool lets teams burst into capacity that would otherwise sit underused, which is exactly why a shared GPU-training account or OU makes sense specifically for AI workloads.</li>
<li>Shadow AI — an unauthorized personal account created to get GPU access faster — is a governance failure, not a technology failure: the guardrails existed, but the legitimate path to get resources was slower than the path around them.</li>
<li>The fix for shadow AI is making the sanctioned account-vending path fast enough that circumventing it stops being the path of least resistance — not a stricter guardrail on a process nobody who's already bypassing it will ever go through.</li>
</ul>
</div>

---

## Points to Remember

- **A landing zone is a pre-built, opinionated baseline — accounts, IAM guardrails, network topology, centralized logging — that new workloads get provisioned into**, instead of every team re-deriving security basics from a blank account.
- **A landing zone is infrastructure as code applied one layer up**, to the organization's account structure rather than to one team's resources inside a single account — the same declared-state, reviewable, reproducible argument Session 7.1 made, at a different scope.
- **An account boundary contains blast radius in a way an IAM policy boundary within one account structurally cannot** — a compromised credential in one account has no cross-account trust path to another account's resources at all.
- **Per-account billing is unambiguous by construction; a shared account's bill depends on tagging discipline**, which is exactly the discipline that erodes under click-ops.
- **A production account can enforce controls that would be painfully slow to also apply to sandbox** — separating accounts lets each environment carry exactly the friction it needs, no more, no less.
- **OUs group accounts by function or environment and attach guardrails at the OU level**; hub-and-spoke networking centralizes DNS, logging, and egress/ingress instead of every spoke account reinventing it; account vending turns account creation from a manual runbook into a reviewable, guardrail-enforced pipeline.
- **A shared GPU-training account or OU exists because GPU quota often needs pooling to be usable at all** — fragmented small allocations are frequently too small for a real training job.
- **Shadow AI is a landing-zone governance failure, not a technology failure** — the guardrails existed, but the sanctioned path to get resources legitimately was slower than the path around them, and the fix is speed, not stricter guardrails nobody circumventing the process will ever encounter.

---

## Quick Check: Fill in the Blanks

1. A __________ is a pre-built, opinionated baseline environment — accounts, IAM guardrails, network topology, centralized logging — that new workloads get provisioned into.
2. A landing zone is itself __________ __ __________, applied to the organization's account structure rather than to one team's resources.
3. An account __________ contains blast radius in a way an IAM policy boundary within one shared account structurally cannot.
4. Organizational __________ group accounts by function or environment, with guardrails attached at the group level so every account placed inside inherits them automatically.
5. __________-and-spoke networking centralizes DNS, logging, and network egress/ingress in one shared account instead of every team's account reinventing it.
6. Account __________ turns new-account creation from a manually executed runbook into a reviewable, guardrail-enforced, self-service pipeline.
7. __________ AI — a team spinning up an unauthorized personal cloud account for faster GPU access — is a landing-zone governance failure, not a technology failure.

**Answers:** 1. landing zone — 2. infrastructure as code — 3. boundary — 4. Units (OUs) — 5. Hub — 6. vending — 7. Shadow

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-09/session-9.2-quiz.md`](../../assessments/quizzes/week-09/session-9.2-quiz.md) · Answer key: [`assessments/answer-keys/week-09/session-9.2-quiz-answers.md`](../../assessments/answer-keys/week-09/session-9.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"What is a landing zone, precisely, and in what sense is it 'infrastructure as code' when the thing being declared is account structure rather than a single VPC?"*
2. *"Give three concrete reasons a company shouldn't put every team's workloads in one shared cloud account, and explain why an IAM policy boundary isn't an adequate substitute for an account boundary."*
3. *"Explain Organizational Units, hub-and-spoke networking, and account vending, and how the three patterns work together in a real landing zone."*
4. *"Why does GPU infrastructure specifically benefit from a shared account or OU, in a way that doesn't apply as strongly to most other infrastructure?"*
5. *"A team explains that they spun up a personal, unauthorized cloud account to get GPU access for a deadline. Is that a technology problem or a governance problem, and what's the actual fix?"*

---

## Core path — guided activity

**Build an account-vending guardrail checker.** You'll write a small Python script that takes an `org_structure.json` (which accounts belong to which OU, and each OU's required guardrails) and an `account_configs.json` (each account's actual settings) and reports every account violating its OU's required guardrails, plus any account that exists entirely outside a known OU — a "shadow" account the landing zone never vetted at all. Full instructions: [`codebase/exercises/week-09/session-9.2/`](../../codebase/exercises/week-09/session-9.2/).

## Pro path — extended challenge

You'll design the **OU structure, a guardrail-per-OU policy, and an account-vending SLA** for a company scaling from 3 to 30 AI teams sharing GPU capacity — deciding what "fast enough" actually means for a legitimate account request, specifically so that the sanctioned path never becomes slow enough that a manager reaches for a personal credit card instead. Full instructions: [`chapters/session-9-2-landing-zones-and-account-structure/project/index.html`](../../chapters/session-9-2-landing-zones-and-account-structure/project/index.html).

## What's next

Session 9.3 — **Platform Engineering** — takes this session's landing zone and asks the next question: once the account structure, guardrails, and network topology exist, how does a platform team turn all of it into a paved road individual product engineers can actually self-serve through, without needing to personally understand every layer underneath.
