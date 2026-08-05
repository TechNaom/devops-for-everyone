# Session 11.2: Secrets Management

**Week:** 11 — Security, Compliance, Cost & FinOps for AI
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 11.1 established the shift-left principle: security is a build-time gate, not a post-incident audit — catch the mistake before it ships, not after it's already in production. Secrets management is shift-left security applied to exactly one risk, and it's the single most common way a real security incident actually starts: a credential that shouldn't be readable ends up readable. Almost every engineer already "knows" not to commit an API key. Almost every team does it anyway, at least once, because the mistake isn't a discipline failure — it's the predictable result of a system where the fastest way to get a service running today is `os.environ["API_KEY"]` sourced from a `.env` file, and nothing about that shortcut naturally produces rotation, scoping, or a record of who used the credential and when. This chapter is the practice: why that sprawl is structural rather than a training problem, what a secrets vault actually buys beyond "the value is encrypted at rest," and the specific, concrete failure modes — including the ones unique to AI infrastructure — that turn one leaked secret into either a two-minute non-event or a days-long incident.

---

## Part 1: Secrets Sprawl Is a Structural Problem, Not a Discipline Problem

### The line everyone writes first

Almost every service's first credential looks like this:

```
OPENAI_API_KEY=sk-proj-...
DATABASE_URL=postgres://admin:hunter2@prod-db:5432/app
```

...sitting in a `.env` file, loaded with a couple of lines of boilerplate, working immediately. It's the correct first move for a prototype. The problem is that nothing about "it works" changes as the service goes from prototype to production — the `.env` file doesn't relocate itself into a managed store the moment real traffic and real money start flowing through it. It stays exactly where it was created, and a `.env` file that's easy to create is, by the same property, easy to `git add` by accident the one time `.gitignore` was set up a commit too late.

### Why "just be more careful" doesn't fix it

It's tempting to treat every leaked-secret incident as a training failure — the engineer who committed the `.env` file should have known better, so the fix is a reminder in the onboarding doc. That framing doesn't survive contact with how often it happens across teams that already have the reminder. The actual cause is structural: a new service needs a working credential *immediately* to do anything at all, and the lowest-friction way to get one — copy a key from a teammate's Slack message, paste it into an environment variable, hardcode it in a config file "just for now" — is also the one with zero built-in rotation, zero scoping to just the service that needs it, and zero record of who has since had access to it. A vault requires setup: a client library, a network call, an auth flow of its own. Every one of those is real friction, and a deadline routes around friction unless the shortcut path has been made *harder* than the correct one — which almost never happens by accident.

<div class="what-is">
<span class="label">What is... shift-left applied to secrets, specifically?</span>
Session 11.1 defined shift-left as catching a security problem at build time instead of after deployment. For secrets, the build-time version of that is a pre-commit or CI-stage scan — tools like <strong>Gitleaks</strong> or <strong>TruffleHog</strong> pattern-match likely credential strings before a commit ever reaches a shared branch, the same way a linter catches a syntax error before a human has to. That catches the accidental commit. It does not, on its own, fix scoping, rotation, or the audit trail a real vault provides — scanning is one layer of shift-left, not the whole solution, which is exactly why this chapter goes further than "add a scanner and call it done."
</div>

<div class="real-world">
<span class="label">The .gitignore that arrived one commit too late</span>
A team started a new internal tool the same way most internal tools start: clone a template, drop a `.env` file in the project root with a database password and an LLM API key, run `git init`, make the first commit. The template's `.gitignore` already excluded `.env` files — but the very first commit, the one that initialized the repo and added the template files, happened before anyone thought to check whether `.gitignore` itself had made it in yet, and in this case it hadn't; it was added in the *second* commit. The `.env` file was in the first commit's history from that point forward, permanently, even after a later commit correctly ignored it going forward and even after the file was deleted from the working tree — because deleting a file doesn't remove it from git history, only from the current checkout. The repo was private for about six weeks before being made public for an open-source spinoff of the tool, at which point the full commit history — first commit included — became visible to anyone. Nobody had been careless in any single step; each individual decision was reasonable in isolation. The sprawl was structural: nothing in the process ever asked "is this credential going somewhere that gets rotated, scoped, and audited," so the answer was quietly "no" from the very first commit.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Secrets sprawl — env vars in `.env` files, hardcoded keys, shared team credentials — isn't a discipline failure; it's the predictable result of a system where the fastest path to a working credential has zero built-in rotation, scoping, or audit trail.</li>
<li>Shift-left scanning (Gitleaks, TruffleHog) catches the accidental commit before it merges, which is valuable, but it's one layer — it doesn't fix scoping or rotation on its own.</li>
<li>Once a secret is in git history, deleting the file doesn't remove it — the exposure persists in every commit that ever contained it, which is exactly why prevention (never committing it) matters more than cleanup after the fact.</li>
</ul>
</div>

---

## Part 2: What a Vault Actually Provides Beyond "Encrypted Storage"

### The trap of thinking a vault is just an encrypted key-value store

It's easy to assume the entire value of a tool like **HashiCorp Vault** or **AWS Secrets Manager** is "the values are encrypted instead of sitting in plaintext." Encryption at rest is table stakes — genuinely necessary, but it's not what actually changes an incident's outcome. A `.env` file's contents, once leaked, are exactly as useful to an attacker whether they were sitting in plaintext on disk or briefly decrypted from an encrypted store and then leaked in decrypted form — the leak itself doesn't care how the secret was stored a moment before. What a real vault provides that a plain encrypted store doesn't is three specific, operational capabilities.

### Dynamic, short-lived credentials

A **static** secret — an API key, a database password — is valid until someone explicitly revokes it, which in practice often means "indefinitely," because revoking it requires someone to notice it needs revoking. A vault that issues **dynamic credentials** flips that default: instead of handing out one long-lived password, it generates a unique, narrowly-scoped credential on demand, with a short time-to-live built in — minutes to hours, not months to never. A database credential that expires automatically in 15 minutes limits the value of a leak by construction: even if it's captured, most of its useful lifetime has already elapsed by the time an attacker could act on it. This is a fundamentally different security property than "rotate this password every 90 days," because it doesn't depend on anyone remembering to act — expiration is the default, not an exception someone has to trigger.

### An audit trail of who accessed what, and when

A `.env` file answers "what's the value of this secret" and nothing else. A vault answers a different, more useful question after an incident: **who requested this specific secret, from what service, at what time.** That audit trail is what turns "we think this key might have been compromised, we're not sure by whom or when" into "this specific service pulled this specific credential at this specific timestamp, and no other service ever has." Without it, an incident response team is reconstructing access patterns from memory and deploy logs — exactly the kind of manual, uncertain reconstruction this course has already argued against in other contexts, just applied here to "who touched this secret" instead of "which request produced this log line."

### Centralized rotation

Rotating a credential that's copy-pasted into six different services' `.env` files means finding all six places it lives, updating each one, and redeploying each service — a coordination problem that grows with every additional place the secret was copied into. A vault that's the single source of truth removes the coordination problem structurally: rotate the secret once, at the vault, and every service that fetches it dynamically (rather than having it baked in at deploy time) picks up the new value on its next fetch, with no separate hunt for every place a copy might be hiding.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Encryption at rest is necessary but isn't the real value of a vault — a leaked secret is equally useful to an attacker whether it sat encrypted or in plaintext a moment before the leak.</li>
<li>Dynamic, short-lived credentials limit blast radius by construction — expiration is the default, not something someone has to remember to trigger.</li>
<li>A vault's audit trail (who accessed what, from where, when) turns incident response from manual reconstruction into a direct lookup — and centralized rotation removes the "find every copy" coordination problem a copy-pasted secret creates.</li>
</ul>
</div>

---

## Part 3: The Real Failure Modes

### A leaked secret with no rotation plan means unbounded blast radius

A secret being leaked and a secret being *actively harmful* are two different events, separated by however long it stays valid after the leak. If there's no rotation plan — no clear, rehearsed process for "revoke this specific credential and issue a replacement right now" — the gap between those two events is however long it takes someone to improvise that process under pressure, for the first time, during an actual incident. That's the real cost of skipping rotation planning: not that leaks happen (they will, eventually, no matter how careful a team is), but that a leak's damage is bounded only by how fast it can be shut off, and "how fast" without a rehearsed plan is measured in tens of minutes, not seconds.

<div class="real-world">
<span class="label">Same leaked key, two different response times</span>
Consider the same event happening to two different teams: a shared, unscoped LLM API key gets accidentally logged in a CI pipeline's build output, and that build log is briefly public before anyone notices.

Team A stored the key in a `.env` file, shared across every service that called the LLM provider, with no vault and no rotation runbook. The on-call engineer's first task isn't revoking the key — it's figuring out where it even lives, because nobody's certain which of the four services that use LLM calls are all pointed at the *same* key versus separate ones. That takes checking each service's deployment config by hand. Once the key is found, revoking it at the provider dashboard is quick, but then each of the four services needs its `.env` updated and a fresh deploy, because the key was baked in at build time, not fetched live. Total time from "we know it leaked" to "every service is running on a new key and the old one is fully dead": 40 minutes, during which the leaked key remained valid and usable by anyone who saw the build log.

Team B stored the same kind of key in a vault, scoped per service, with each service pulling a short-lived credential on a schedule rather than having a static key baked in. The on-call engineer revokes the one compromised credential at the vault directly — a single action, because the vault's audit log already shows exactly which service and which credential ID were tied to that CI job. The other three services were never affected, because their credentials were separately scoped from the start; there was never a "wait, do the others share this key too" question to answer. Each affected service's next scheduled credential fetch picks up a fresh value automatically, no manual redeploy required. Total time from "we know it leaked" to "the compromised credential is fully dead and nothing else was ever at risk": under 2 minutes.

Nothing about Team B's incident was luck — every minute Team A spent was spent on a problem Team B's system had already made structurally impossible: not knowing what shared a key, and not having a way to kill one credential without touching the others.
</div>

### A vault with a single seal key or root token is itself a single point of failure

It's a natural instinct, once a team adopts a vault, to treat it as the solved problem — every secret now lives in one place, behind one lock. That instinct misses that "one lock" can just relocate the single point of failure rather than eliminate it. A vault typically has an unseal mechanism (a seal key, sometimes split into multiple shares) and often a root token with unrestricted access to everything the vault holds. If that seal key or root token is itself stored casually — a single copy in one engineer's password manager, or worse, hardcoded somewhere — then the vault hasn't removed the single-point-of-failure problem, it's concentrated it: instead of one of many secrets being exposed, compromising that one key now exposes *everything* the vault protects, all at once. The standard mitigation is **splitting the unseal key across multiple holders** (Vault's built-in Shamir secret-sharing is one common mechanism) so no single person or single stored copy can unseal the vault alone, and treating the root token as something used briefly for emergency operations and re-generated afterward, never as a day-to-day credential.

### Secrets baked into container images or leaked through CI logs

A secret injected into a container image at build time — `ENV OPENAI_API_KEY=sk-...` in a Dockerfile, or a `.env` file `COPY`'d into the image — becomes part of that image's layers permanently. Anyone who can pull the image, including from a registry that's more open than intended, can extract the secret, and because it's baked into a layer, deleting it in a later layer doesn't remove it any more than deleting a file removes it from git history. CI logs are a related, easy-to-miss version of the same failure: a build step that echoes an environment variable for debugging, or a tool that prints its full configuration on startup "for troubleshooting," can put a secret in plaintext into log output that's retained, searchable, and often has much looser access controls than the secret store itself. Both failure modes share the same root cause as Part 1's `.env`-in-git story: a secret ended up somewhere more durable and more widely readable than anyone intended, because nothing in the pipeline was designed to prevent it.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A leaked secret with no rotation plan means the blast radius is bounded only by how long it takes to improvise a response under pressure — a rehearsed plan is the difference between minutes and under 2.</li>
<li>A vault with a casually-stored seal key or root token doesn't remove the single-point-of-failure problem, it concentrates it — splitting the unseal key across multiple holders and treating the root token as emergency-only are the standard mitigations.</li>
<li>Secrets baked into container image layers or echoed into CI logs both share the same root cause as a committed `.env` file: the secret ended up somewhere more durable and more widely readable than intended, because nothing in the pipeline was designed to prevent it.</li>
</ul>
</div>

---

## Part 4: The AI-Specific Angle

### An unscoped LLM API key means unbounded spend, not just unbounded access

Everything in Part 3 applies to any secret. An LLM API key breaks an assumption that held for most infrastructure credentials before AI workloads became common: a leaked database password lets an attacker read or write data, which is bad, but it doesn't directly cost money per action taken. A leaked LLM API key does — every call made with it is billed, in real time, at whatever rate the provider charges, with no natural ceiling beyond whatever spend limit was configured (if any was). Combine that with the scoping failure from Part 1 — one API key shared across every service in an org instead of a separate, narrowly-scoped key per team or per service — and a single compromised key doesn't just expose one service's functionality, it exposes the *entire org's* LLM budget to whoever has the key, because nothing about the key itself limits which service or team is allowed to use it.

<details class="go-deeper">
<summary>Go Deeper: why does per-service scoping matter even before anything leaks?</summary>
<p>
Per-service, per-team API key scoping isn't purely an incident-response mitigation — it changes what's *knowable* day to day, not just what's contained after a leak. With one shared key across every service, a sudden spike in LLM spend can't be attributed to a specific service or team without separately correlating request logs, timestamps, and deploy history after the fact — the same "who did what" reconstruction problem Part 2 described for vault audit trails, except now it's about cost instead of security. With a scoped key per service, a spend spike is immediately attributable — the billing dashboard already shows which key it was, and that key maps to exactly one service. Scoping turns "which team's usage spiked our bill this month" from a forensic exercise into a direct read of data you already have, the same way per-operation golden signals turned "why was this request slow" from a guess into a direct read in Week 10.
</p>
</details>

### Model weights and fine-tuning data credentials are themselves sensitive secrets

It's tempting to think of "secrets" as exclusively API keys and database passwords, and to treat model artifacts as ordinary build output. That framing misses two things specific to AI infrastructure. First, the **credentials that grant access to a model weights bucket or a fine-tuning dataset store** are secrets in exactly the same sense as a database password — a cloud storage IAM key that can read a proprietary fine-tuned model's weights deserves the same vault-backed, scoped, rotated treatment as any other credential, not casual storage in a `.env` file because "it's just for the training pipeline." Second, in some cases the artifact itself — the trained weights, or a dataset containing sensitive or licensed training data — is the sensitive thing the credential exists to protect, meaning the access-control failure mode isn't limited to "someone read a password," it extends to "someone exfiltrated a model that took real money and real proprietary data to produce." Treating the credentials that gate access to those artifacts with the same rigor as any other secret — vaulted, scoped, rotated, audited — is a direct extension of this chapter's argument into infrastructure that didn't exist in the same form before AI workloads made it common.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A leaked LLM API key has a cost dimension ordinary infrastructure secrets don't — every call made with it is billed in real time, with no natural ceiling beyond a configured spend limit.</li>
<li>An unscoped key shared across every service means one compromise exposes the entire org's LLM budget, not just one service's functionality — the same scoping argument from Part 3, applied to spend instead of just access.</li>
<li>Credentials that gate access to model weights and fine-tuning data are secrets too, and deserve the same vault-backed treatment — because in some cases the artifact they protect, not just the credential itself, is what a leak would actually cost.</li>
</ul>
</div>

---

## Points to Remember

- **Secrets sprawl is structural, not a discipline problem** — the fastest path to a working credential has zero built-in rotation, scoping, or audit trail, and a vault only wins if the correct path is made easier than the shortcut, which doesn't happen by accident.
- **A vault's real value is dynamic short-lived credentials, an audit trail, and centralized rotation** — not encryption at rest, which is necessary but doesn't change what a leak actually costs.
- **A leaked secret with no rotation plan means unbounded blast radius** — the gap between "leaked" and "harmless" is however long it takes to improvise a response under pressure, and a rehearsed plan is the difference between roughly 40 minutes and under 2.
- **A vault with a casually-stored seal key or root token concentrates the single-point-of-failure problem instead of removing it** — split the unseal key across multiple holders, treat the root token as emergency-only.
- **Secrets baked into container image layers or echoed into CI logs share the same root cause as a committed `.env` file** — the secret ended up somewhere more durable and more widely readable than intended.
- **An unscoped LLM API key means unbounded spend, not just unbounded access** — every call is billed in real time, and per-service scoping makes spend attribution a direct read instead of a forensic reconstruction, even before anything leaks.
- **Model weights and fine-tuning data credentials are secrets too** — they deserve the same vault-backed, scoped, rotated treatment as any database password, because what they protect can be as costly to lose as the credential itself.

---

## Quick Check: Fill in the Blanks

1. Secrets sprawl is a __________ problem, not a discipline failure — the fastest path to a credential has no built-in rotation or scoping.
2. A vault's real value beyond encryption is dynamic short-lived credentials, an __________ trail, and centralized rotation.
3. A leaked secret with no __________ plan means its blast radius is bounded only by how fast a response can be improvised under pressure.
4. A vault's unseal key or root token, if stored casually, __________ the single-point-of-failure problem instead of removing it.
5. Deleting a secret from a later git commit or container image layer does not remove it from __________.
6. An unscoped LLM API key means unbounded __________, not just unbounded access, because every call is billed in real time.

**Answers:** 1. structural — 2. audit — 3. rotation — 4. concentrates — 5. history (or the earlier layer) — 6. spend

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-11/session-11.2-quiz.md`](../../assessments/quizzes/week-11/session-11.2-quiz.md) · Answer key: [`assessments/answer-keys/week-11/session-11.2-quiz-answers.md`](../../assessments/answer-keys/week-11/session-11.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why is secrets sprawl a structural problem rather than something you fix by telling engineers to be more careful?"*
2. *"What does a secrets vault actually provide beyond encrypting values at rest?"*
3. *"Walk through why a leaked secret with no rotation plan can turn a 2-minute non-event into a 40-minute incident."*
4. *"How can a vault itself become a single point of failure, and what's the standard mitigation?"*
5. *"Why does an unscoped LLM API key matter differently than an unscoped database credential?"*

---

## Core path — guided activity

**Build a secrets sprawl auditor.** You'll work with `secrets_inventory.json`, a fixture simulating 15 secrets across a mid-size org — some properly vaulted, some scattered across committed `.env` files, hardcoded strings, and echoed CI logs. You'll implement three functions: one that flags every secret living outside the vault, one that computes a specific secret's blast radius (which services are exposed, and how much monthly spend is at risk if it's an LLM key), and one that reports which secrets are leaked, never rotated, or overdue for rotation. Full instructions: [`codebase/exercises/week-11/session-11.2/`](../../codebase/exercises/week-11/session-11.2/).

## Pro path — extended challenge

You'll design a **vault migration and incident-response plan** for `infer-svc`, given a real (simulated) postmortem where a leaked, unscoped, un-rotated LLM API key turned into a 40-minute incident with unbounded spend exposure — deciding migration priority order, a scoping and rotation policy, and, just as important, which secrets *don't* need aggressive rotation given the real operational overhead trade-off. Full instructions: [`chapters/session-11-2-secrets-management/project/index.html`](../../chapters/session-11-2-secrets-management/project/index.html).

## What's next

Session 11.3 — **Supply Chain Security** — takes this session's argument one step further: a leaked *publishing* credential isn't just a secrets-management failure, it's a supply-chain attack vector, because it can be used to push a malicious version of something many other teams or users pull and trust automatically.
