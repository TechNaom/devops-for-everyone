# Session 9.5: The LLM Gateway / Routing Layer

**Week:** 9 — Cloud & AI Platform Engineering
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 9.3 made the general case for platform engineering: build the repeated infrastructure once, as a paved road, instead of forty times, badly. Session 9.4 got concrete about what an AI platform's paved road is built from — model registries, feature stores, vector-database infrastructure. This session covers the piece of that paved road every team's application actually touches on every single request: the **LLM gateway**, a single internal service every application routes its LLM calls *through*, instead of each team calling OpenAI, Anthropic, or whichever provider directly with its own raw API key. Without one, every team independently reinvents credential management, model selection, retry logic, and cost tracking — and, as this chapter's worked scenario shows, one team's bug can silently become every other team's outage, with nobody able to explain why until someone manually stitches logs together across teams that never should have been coupled together in the first place.

---

## Part 1: What an LLM Gateway Is, and Why Centralize It

### The default, decentralized shape

Without a gateway, every application that calls an LLM holds its own real provider API key, calls the provider's endpoint directly, and implements its own logic for everything downstream of "make the request" — which model to use, what to do on a timeout, how to track what it spent. That's the default shape teams fall into by accident, not by decision, the same way an undifferentiated CI/CD pipeline (Session 8.1) is the default shape a team falls into when nobody deliberately draws a boundary. It works fine for one team's one prototype. It stops working the moment a second team exists, because now there are two teams independently holding real provider credentials, two independently-written retry loops, and zero shared visibility into what either one is actually spending or doing.

### What a gateway changes

An **LLM gateway** sits between every application and every model provider. Applications authenticate to the gateway — an *internal* service — instead of authenticating directly to OpenAI, Anthropic, or any other provider. The gateway is the only thing that holds real provider credentials; it exchanges an application's internal request for a real, credentialed call to whichever provider and model the routing policy selects.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">before-and-after-the-gateway.txt</span>
</div>
<pre><code>WITHOUT A GATEWAY (decentralized):
  search-svc   --[real provider API key #1]--> OpenAI
  growth-svc   --[real provider API key #2]--> OpenAI
  platform-svc --[real provider API key #3]--> Anthropic
  (three teams, three real credentials, three retry/routing implementations,
   zero shared visibility into cost or usage)

WITH A GATEWAY (centralized):
  search-svc   --[internal gateway token]--\
  growth-svc   --[internal gateway token]----> LLM GATEWAY --[the one real credential set]--> OpenAI / Anthropic / ...
  platform-svc --[internal gateway token]--/        |
                                                      +-- routing, caching, quotas, logging, in one place</code></pre>
</div>

This is the same "shrink the credential surface" argument Session 8.3's GitOps made for pull-based deployment over push-based CI credentials, one layer up the stack. GitOps's case was: don't hand every CI pipeline standing production credentials — let a cluster-side agent pull instead, so a compromised pipeline can't act as production. The gateway's case is structurally identical: don't hand every application team a real, billable provider API key — let a small, heavily monitored internal service hold the real credentials instead, so a compromised or careless application can leak only an internal gateway token, not a key that works directly against a provider's billing account.

<div class="what-is">
<span class="label">What is... a credential surface, precisely?</span>
A credential surface is the full set of places a given secret is stored, used, or could be exposed from — every config file, environment variable, log line, or process that holds it. Every application team independently holding a real provider API key means the credential surface for "can spend money against our provider account" is as large as the number of teams and their entire deployment footprints. Route every call through one gateway instead, and the real provider credential lives in exactly one place — a much smaller, much more auditable surface, even though the *number* of things making LLM calls hasn't shrunk at all.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Without a gateway, every team independently holds a real provider API key and reimplements routing, retries, and cost tracking on its own.</li>
<li>A gateway is the one internal service every application authenticates to instead — it's the only thing holding real provider credentials.</li>
<li>This shrinks the credential surface the same way GitOps's pull-based deployment shrinks it for CI — fewer places a real, damaging credential can leak from, even though the number of callers hasn't changed.</li>
</ul>
</div>

---

## Part 2: Routing — Picking the Right Model, Live

### Model selection stops being a hardcoded choice

Session 1.3 built a filter-then-rank framework for choosing a model: filter out anything that structurally can't meet a requirement (context length, modality, licensing), then rank what's left on cost, latency, and capability for the task at hand. Without a gateway, that framework lives in a slide deck or a one-time decision baked into each application's code — `search-svc` hardcodes "call gpt-X," `growth-svc` hardcodes "call claude-Y," and neither one revisits that choice unless someone remembers to.

A gateway turns that framework into **live infrastructure**. Instead of an application hardcoding a specific provider and model, it tags its request with what it actually needs — "simple classification, optimize for cost" or "needs frontier reasoning" — and the gateway's routing policy decides, per request, which model actually serves it. The filter-then-rank decision doesn't happen once, at development time, by a person; it happens on every request, against policy that can change without any application redeploying.

### Failover falls out of the same mechanism

The same routing layer that picks a model based on a capability tag can also pick a *backup* provider when the primary one is down. If every application called its provider directly, a provider outage means every application independently needs its own retry-and-fallback logic — and most won't have it, because writing good fallback logic isn't any single team's core job. Centralize routing at the gateway, and provider failover becomes one policy, maintained in one place, that every application benefits from automatically the moment the gateway's health check notices a provider is failing.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Routing operationalizes Session 1.3's filter-then-rank framework as live policy, not a one-time hardcoded choice baked into each application.</li>
<li>Applications tag requests by need ("optimize for cost," "needs frontier reasoning"); the gateway decides which model actually serves that request, and can change the policy without any application redeploying.</li>
<li>Provider failover falls out of the same mechanism — one shared routing policy handles an outage for every application, instead of each team needing its own retry logic.</li>
</ul>
</div>

---

## Part 3: Caching — Cutting Cost and Latency on Repeated Prompts

### Exact-match caching

The simplest case: if a gateway sees the exact same prompt text it's already served an answer for, it can return the cached response instead of paying for and waiting on another provider call. This is straightforward — no ambiguity about whether the cached answer is actually correct for the new request, because the new request *is* the old one, verbatim. The trade-off is a limited hit rate: real traffic rarely repeats prompts character-for-character often enough for exact-match caching alone to save much.

### Semantic caching, and why the threshold is the whole problem

**Semantic caching** compares a new prompt's meaning — typically via embedding similarity — against previously-seen prompts, and serves a cached answer if a past prompt is similar *enough*, even if the text isn't identical. The potential hit rate is much higher, because real traffic has far more near-duplicate prompts than exact duplicates. But semantic caching is riskier in a way exact-match caching structurally isn't: two prompts can sit close together in embedding space without actually warranting the same answer. "Summarize this contract's termination clause" and "summarize this contract's payment clause" can be embedding-similar while requiring completely different answers.

That risk is entirely managed by one number: the **similarity threshold** that decides how close is "close enough" to serve a cached response. Get it wrong in either direction and the cache stops doing its job:

<div class="output-block">
<span class="output-label">The similarity-threshold trade-off</span>
<pre><code>Threshold too STRICT (high similarity required):
  -> fewer cache hits, most near-duplicate prompts still go to the
     provider -- the cache barely helps, but it's also basically never
     wrong when it does hit.

Threshold too LOOSE (low similarity required):
  -> more cache hits, cost and latency improve -- but some of those
     hits serve a WRONG cached answer to a subtly different question,
     and the user has no way to know the answer wasn't actually
     computed for what they asked.</code></pre>
</div>

There's no threshold that's correct in the abstract — it has to be tuned against the actual cost of serving a wrong-but-plausible-looking answer for a given use case, which is a very different cost for "summarize this public blog post" than for "answer this question about a customer's contract terms." A gateway is exactly the right place to own that tuning, once, instead of every team either skipping semantic caching entirely (losing the cost and latency win) or building their own ad hoc version with no consistent threshold policy at all.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Exact-match caching is safe and simple, but only catches literal repeats — real traffic rarely repeats prompts verbatim often enough for it alone to matter much.</li>
<li>Semantic caching serves a cached answer to a similar-but-not-identical prompt, with a much higher potential hit rate — and a real risk that "similar" doesn't mean "warrants the same answer."</li>
<li>The similarity threshold is the entire risk surface: too strict wastes the cache's value, too loose risks serving a wrong cached answer to a subtly different question, and the right threshold depends on how costly a wrong-but-plausible answer actually is for that use case.</li>
</ul>
</div>

---

## Part 4: Rate-Limiting, Quota Enforcement, and Why Centralizing Them Matters

### Per-team budgets, enforced in one place

A gateway is also the natural place to enforce **per-team (or per-application) request and token quotas** — a budget for how much a given team can spend or call in a given time window, checked and enforced centrally rather than left to each application to self-police. Without that, nothing stops one team's bug — a retry loop with no backoff, a feature that's more expensive than anyone budgeted for — from silently consuming far more than anyone expected, with no gate anywhere to catch it before it becomes a real problem.

<div class="real-world">
<span class="label">One Team's Retry Loop, Everyone's Outage</span>
A newly-shipped feature has a subtle bug: on a failed LLM call, it retries in a tight loop with no backoff. Because every team calls the provider directly with its own API key, nobody else's traffic is affected at first — the buggy team's own bill climbs, and that's the whole blast radius, or so everyone assumes. It turns out billing and rate limits are actually pooled at the *provider* level across the whole organization, even though each team's credentials are separate — a fact nobody had reason to check until it mattered. The runaway team's retry volume trips the provider's org-wide rate limit, and suddenly every other team's LLM calls start failing too. Nobody has any visibility into *why* — each team only sees its own calls failing against a provider that, from its own logs, looks completely healthy — until someone manually correlates request volume across teams and finds the retry loop. A gateway with per-team rate limits enforced internally would have throttled just the buggy team's traffic at the source, long before it reached the provider at all, and every other team's calls would never have been touched.
</div>

### Why centralizing this specifically pays off

Enforcing quotas per-team at the gateway — rather than leaving each application to track and limit its own usage — buys three things no single team gets by acting alone:

- **A shared provider limit can't become a shared outage.** If the provider pools rate limits or billing across the organization (as the scenario above shows, often invisibly), then one team's mistake blocked only by its own internal discipline is one team's mistake away from blocking everyone. A gateway enforcing quotas *before* a request ever reaches the provider stops a runaway team's traffic without needing the provider to be the one drawing the line.
- **Cost visibility and attribution, for free.** A gateway that routes every request necessarily sees which team made it, which model served it, and how many tokens it cost — which means "who spent what" is a query against gateway logs, not an archaeology project stitched together after the fact. This is the same auditability argument Session 8.3 made for GitOps — a system that already has to know the full state of what's happening naturally becomes the source of truth for reporting on it — and it previews Week 11's FinOps content directly: cost attribution has to exist as a byproduct of normal operation, not as a special project someone runs once a quarter.
- **One place to enforce safety and prompt-injection filtering, consistently.** Input and output filtering is the kind of thing every team should do and, left to each team individually, is exactly the kind of thing some teams will implement carefully, some will implement halfway, and some will forget entirely. A gateway that filters every request on the way through applies the same policy to every team's traffic, without depending on every individual team remembering to.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Per-team quotas enforced centrally stop one team's bug from silently exhausting a shared budget or triggering a provider-level rate limit that blocks every other team too.</li>
<li>The worked scenario's core lesson: separate credentials don't mean separate blast radius if the provider pools limits underneath — only a gateway enforcing quotas before the provider sees the traffic actually contains the damage.</li>
<li>Centralizing at the gateway also gives cost visibility/attribution for free (previewing Week 11's FinOps) and one consistent place to enforce safety/prompt-injection filtering, instead of relying on every team to implement it correctly on its own.</li>
</ul>
</div>

---

## Points to Remember

- **An LLM gateway is the one internal service every application routes its LLM calls through** — applications authenticate to it, not directly to a provider, which shrinks the real credential surface to one place.
- **This is the same "shrink the credential surface" argument Session 8.3 made for GitOps** — pull-based deployment over push-based CI credentials — applied one layer up the stack.
- **Routing turns Session 1.3's filter-then-rank model-selection framework into live infrastructure** — a request's tagged need decides which model serves it, per request, without any application redeploying.
- **Provider failover falls out of the same routing mechanism** — one shared policy handles an outage for every application, instead of each team needing its own fallback logic.
- **Exact-match caching is safe but low-yield; semantic caching has a much higher potential hit rate but lives or dies on its similarity threshold** — too strict wastes the cache, too loose risks serving a wrong answer to a subtly different question.
- **Per-team quotas enforced centrally stop one team's mistake from becoming everyone's outage**, especially where provider-level rate limits or billing are pooled underneath separate credentials.
- **Centralizing usage tracking at the gateway gives cost attribution and consistent safety filtering as a natural byproduct**, not a special project bolted on after the fact.

---

## Quick Check: Fill in the Blanks

1. An LLM gateway shrinks the __________ __________ by being the one place that holds real provider credentials, instead of every team holding its own.
2. Routing turns Session 1.3's filter-then-rank framework into __________ infrastructure — a decision made per request, not once at development time.
3. __________-match caching only catches literal repeats; __________ caching catches similar-but-not-identical prompts using embedding similarity.
4. The entire risk of semantic caching is managed by one number: the similarity __________.
5. In the worked scenario, one team's retry loop became everyone's outage because the provider pooled rate limits __________ separate per-team credentials.
6. A gateway naturally provides cost __________ as a byproduct of routing every request, previewing Week 11's FinOps content.

**Answers:** 1. credential surface — 2. live — 3. Exact; semantic — 4. threshold — 5. despite / underneath — 6. visibility (or attribution)

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-09/session-9.5-quiz.md`](../../assessments/quizzes/week-09/session-9.5-quiz.md) · Answer key: [`assessments/answer-keys/week-09/session-9.5-quiz-answers.md`](../../assessments/answer-keys/week-09/session-9.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why route every application's LLM calls through an internal gateway instead of letting each team call the provider directly? What does centralizing credentials actually buy you?"*
2. *"Explain the difference between exact-match and semantic LLM response caching, and why the similarity threshold is the entire risk surface of semantic caching."*
3. *"Walk through how an LLM gateway operationalizes a model-selection framework as live infrastructure, rather than a one-time hardcoded choice."*
4. *"Describe a scenario where separate per-team API credentials failed to contain the blast radius of one team's bug, and explain specifically what a gateway would have done differently."*
5. *"Why does centralizing rate-limiting at a gateway give you cost visibility 'for free,' and how does that connect to what a FinOps practice needs?"*

---

## Core path — guided activity

**Build an LLM gateway simulator.** You'll write a small Python script that takes a sequence of simulated incoming requests (`requests.json` — team, estimated token count, routing-priority tag) and a routing/quota policy (`team_quotas.json` — per-team token budget and per-priority-tag model routing rules), and implements three functions that route each request to the correct model, track cumulative token usage per team against its quota (flagging or rejecting anything that would exceed it), and apply a simple exact-match cache that skips quota consumption on a repeated prompt. Full instructions: [`codebase/exercises/week-09/session-9.5/`](../../codebase/exercises/week-09/session-9.5/).

## Pro path — extended challenge

You'll design the gateway's **semantic-cache similarity-threshold policy and quota-exhaustion response policy** — given the simulator's data showing one team about to exhaust its quota and a semantic-cache near-miss that risked serving a wrong cached answer, decide and justify a similarity threshold, and choose (and justify) whether quota exhaustion should mean a hard reject, a degrade-to-cheaper-model fallback, or a queue — for different request priorities. Full instructions: [`chapters/session-9-5-the-llm-gateway-routing-layer/project/index.html`](../../chapters/session-9-5-the-llm-gateway-routing-layer/project/index.html).

## What's next

Session 9.6 — **Week 9 Lab: Mini Build Day** — takes everything from this week's sessions on cloud landing zones, platform engineering, and the AI platform building blocks, including this session's gateway, and has you assemble them into a single hands-on lab build.
