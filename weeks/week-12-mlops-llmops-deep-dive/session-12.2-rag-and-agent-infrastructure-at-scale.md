# Session 12.2: RAG & Agent Infrastructure at Scale

**Week:** 12 — MLOps/LLMOps Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 12.1 covered the model lifecycle end to end — build, evaluate, deploy, monitor, retrain, repeat. RAG (retrieval-augmented generation) systems and agents are still models going through that exact same lifecycle; nothing in Session 12.1 stops applying. What changes is the operational surface area around the model. A stateless LLM API call has one thing that can go stale or misbehave: the model weights themselves, and those only change on a deliberate deploy. A RAG system adds a second, independently-failing component — the retrieval index — that can silently drift out of sync with reality between deploys, with the model still answering every question fluently and confidently regardless of whether what it retrieved was current. An agent with tool-calling access adds a third new failure surface entirely: the system can now take *actions*, not just generate text, and a model has no inherent mechanism for bounding how many actions it takes or how much those actions cost before something outside the model steps in. This chapter covers both of these production-specific operational problems — index freshness as a genuine SLA, and infrastructure-layer bounding of what an agent is allowed to do — using a support-chatbot company's stale-index incident and a tool-calling agent's runaway loop as the two worked examples, and it leans directly on Session 11.4's infra-layer-bounding argument and Session 11.5's runaway-retry-loop FinOps story rather than re-deriving either from scratch.

---

## Part 1: What's Structurally Different About RAG and Agents in Production

### A stateless call has one moving part; RAG and agents have more

A plain LLM API call — prompt in, completion out, no external lookup, no side effects — has exactly one thing that determines its behavior: the model weights, which are fixed between deployments. Monitoring it is comparatively simple: latency, error rate, output quality against an eval set (Session 12.1's territory). A **RAG system** inserts a retrieval step before generation — a vector-database lookup against an index built from some external corpus — and that index is now a second, independently-updated piece of state sitting between "the model is healthy" and "the answer is correct." The model can be functioning perfectly, passing every eval Session 12.1 would run against it, and still generate a confidently wrong answer because the *retrieved context it was handed* was stale, incomplete, or simply wrong. An **agent** with tool-calling access adds a third dimension: the system doesn't just read and generate anymore, it can call external tools — search the web, hit an internal API, write to a ticketing system — and each of those calls can trigger another LLM call using the tool's result, which can trigger another tool call, and so on. None of this exists in a stateless call, and none of the monitoring built for a stateless call catches it.

<div class="what-is">
<span class="label">What is... a vector index, in this context?</span>
A vector index is the searchable data structure a RAG system's retrieval step queries: source documents get chunked, each chunk gets converted to a numeric embedding, and the embeddings get stored in a vector database (Session 9.4's "vector-DB infrastructure as a platform building block") so a user's query can be embedded the same way and matched against the nearest chunks by similarity. The index is built once from a source corpus and then has to be kept in sync with that corpus going forward — every time the underlying documents change, the index either gets updated to reflect that change (reindexing) or it doesn't, and if it doesn't, the index just keeps confidently returning chunks from whatever the corpus looked like the last time it was built.
</div>

### Retrieval latency, freshness, and the context-window cost tie-back

Retrieval adds a real latency budget line that a stateless call doesn't have: a vector-DB query, typically tens to a couple hundred milliseconds for a well-tuned index, sits in the critical path before generation can even start — and unlike generation latency, which scales predictably with output length, retrieval latency can spike unpredictably if the index is under load, poorly sharded, or has grown far past its original sizing. **Index freshness** is the second new dimension, and it deserves to be treated as an actual SLA — a stated maximum staleness window (e.g., "this index is reindexed at least once every 24 hours") — not an implicit assumption nobody wrote down. The third dimension ties straight back to Session 11.5's token-cost math: retrieved context gets injected directly into the prompt, so a RAG request's token count, and therefore its cost, is a direct function of how many chunks get retrieved and how large they are — a request carrying 6,000 tokens of retrieved context costs meaningfully more than the same question answered with no retrieval at all, and a retrieval step that's over-fetching (pulling more or larger chunks than the answer actually needs) is a cost problem hiding inside what looks like a quality decision.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A stateless LLM call has one moving part (model weights); a RAG system adds a second (the retrieval index) and an agent adds a third (tool-call/action loops) — each is an independent new failure surface with no analog in the stateless case.</li>
<li>A RAG system can pass every model-quality eval from Session 12.1 and still answer confidently wrong, because the retrieved context handed to the model, not the model itself, is stale or wrong.</li>
<li>Retrieval adds a real latency budget line before generation even starts, index freshness deserves to be a stated SLA rather than an assumption, and retrieved-context size is a direct driver of token cost (Session 11.5) — over-fetching context is a cost problem disguised as a quality decision.</li>
</ul>
</div>

---

## Part 2: RAG-Specific Operational Discipline

### Reindexing pipelines and freshness monitoring

Given Part 1's framing — the index is state that can drift independently of the model — the operational discipline a production RAG system needs is the same shape as any other pipeline: a scheduled or event-triggered **reindexing job** that pulls the latest source documents, rebuilds or incrementally updates the index, and, critically, **records when it last succeeded**, per collection if the corpus is split into more than one. That last part is the piece teams skip. A reindex job that runs and silently fails leaves an index that looks, from the outside, identical to a healthy one — the vector database still answers queries, still returns results with confidence scores, still responds in normal latency. The only way to tell the difference between "this index was rebuilt six hours ago" and "this index was rebuilt three weeks ago and the job has been failing silently since" is to track a `last_reindexed` timestamp per collection and alert when it exceeds the freshness SLA — the same golden-signal discipline Week 10 argues for, applied to a data-freshness signal instead of latency or error rate.

<div class="what-is">
<span class="label">What is... a retrieval confidence threshold, and the escalate-vs-answer decision it drives?</span>
Most vector-DB queries return a similarity or confidence score alongside each retrieved chunk — a number indicating how closely the chunk matched the query. A **retrieval confidence threshold** is a policy decision: below some score, the system doesn't trust the retrieved context enough to generate an answer from it directly. The judgment call that decision drives is explicit and has two options, not one — **answer anyway** (generate a response from whatever was retrieved, even though confidence is low) or **escalate/refuse** (tell the user the system isn't confident enough, and either hand off to a human or ask a clarifying question). Answering anyway with low-confidence context is the single most dangerous default in a production RAG system, because the model still generates fluent, confident-sounding prose regardless of how weak the underlying retrieval was — nothing about a low confidence score makes the model's tone hedge accordingly unless the system is explicitly built to make it hedge, or to refuse outright.
</div>

### Why "answer anyway" is the default failure mode

The reason teams end up shipping "answer anyway" as the default, even when nobody decided that deliberately, is that it's the path of least resistance: a RAG pipeline with no explicit confidence-threshold check just always generates a response, because generation doesn't itself check anything about retrieval quality — it takes whatever context it's handed and produces the most fluent completion it can from it. Building the escalate/refuse path requires someone to add an explicit branch: check the top retrieved chunk's confidence score against a threshold, and if it's below that threshold, don't call the generation step with that context at all — return a "I don't have a confident answer for this" response, or route to a human, instead. Skipping that branch doesn't cause an obvious failure; it causes a *quiet* one, because a confidently-worded low-confidence answer looks, to a user with no visibility into retrieval internals, identical to a confidently-worded high-confidence one.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A reindexing pipeline needs to record a per-collection <code>last_reindexed</code> timestamp and alert against a freshness SLA — a silently-failing reindex job leaves an index that looks healthy from every external signal except that one.</li>
<li>A retrieval confidence threshold drives an explicit answer-anyway-vs-escalate/refuse decision — this is a policy choice a team has to make deliberately, not an emergent property of the pipeline.</li>
<li>"Answer anyway" becomes the default failure mode specifically because it requires no extra code — generation happily produces a fluent, confident-sounding response from weak context unless something explicitly checks confidence first and routes low-confidence cases away from generation.</li>
</ul>
</div>

---

## Part 3: The `lumen-support` Stale-Index Incident

`lumen-support` runs an AI support chatbot backed by RAG over their help-center documentation, split into three collections: `billing`, `product`, and `legal`. The company migrates its help center to a new CMS. As part of the migration pipeline, `product` and `legal` get reindexed automatically against the new CMS's API without incident. `billing`'s reindex job also runs — and fails, silently, because of a permissions issue with the new CMS's API that nobody catches: the job exits without an error loud enough to trip any alert, because no alert was wired to a per-collection freshness check in the first place, only a generic "did the reindex script run" check that counts a failed-but-executed run as a success.

<div class="real-world">
<span class="label">Twenty-three days of confidently wrong refund answers</span>
`lumen-support`'s stated freshness SLA is 24 hours — no collection should go more than a day without a successful reindex. The `billing` collection's reindex job has been silently failing since the CMS migration, and nobody notices for **23 days**. During that window, the chatbot answers **340 billing-related queries**, every one of them retrieving context from the stale, pre-migration index — including a refund policy that changed as part of the migration. Of those 340 queries, **61 result in a customer being quoted an incorrect refund amount**, because the bot cited the old policy with exactly the same fluent confidence it would have used citing the current one — nothing about retrieval hitting a 23-day-stale index changed the tone or hedged the answer. The pattern only surfaces when a customer support escalation traces a specific wrong-refund complaint back to the chatbot, and someone finally checks: pulling `billing`'s `last_reindexed` timestamp against the other two collections' timestamps takes **under an hour** to spot the gap once someone actually looks. The information needed to catch this — a per-collection freshness timestamp, compared against a 24-hour SLA — existed the entire 23 days. Nobody was monitoring it.
</div>

Two separate things went wrong here, and it's worth naming both. The first is the CMS permissions bug itself — a one-time technical cause, specific to this migration, that would need its own fix (correct the new CMS API credentials the reindex job uses). The second, and the one this chapter cares about, is that nothing in `lumen-support`'s operational setup would have caught this regardless of what specifically caused the reindex to fail — any silent reindex failure, for any reason, on any collection, would have produced the identical 23-day blind spot, because freshness wasn't a monitored signal at all. Fixing the permissions bug fixes this specific incident. Adding a per-collection `last_reindexed` alert against the 24-hour SLA fixes the *class* of incident — the same "fix the incident vs. fix the underlying gap" distinction Session 11.5's unattributed-cluster-spike story makes about cost monitoring, here applied to data freshness.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li><code>lumen-support</code>'s <code>billing</code> collection reindex job silently failed for 23 days against a 24-hour freshness SLA, while <code>product</code> and <code>legal</code> reindexed correctly — the chatbot kept answering billing questions fluently from stale, pre-migration context the entire time.</li>
<li>340 billing queries were answered against the stale index; 61 resulted in an incorrect refund amount being quoted, discovered only via a customer escalation.</li>
<li>Root cause was found in under an hour once someone finally checked per-collection <code>last_reindexed</code> timestamps — the signal needed to catch this existed the whole time; nothing was watching it.</li>
<li>The permissions bug that caused this specific failure is one fix; a per-collection freshness alert against the SLA is the fix that prevents the entire class of incident, regardless of what causes the next silent reindex failure.</li>
</ul>
</div>

---

## Part 4: Agent Infrastructure — Bounding What the Model Is Allowed to Do

### The same infra-layer principle, now applied to reliability and cost

Session 11.4 built the argument that a model can't be trusted to defend itself against prompt injection — the fix has to live at the infrastructure layer, bounding what the model and its tools are *allowed* to do, independent of what the model itself decides is appropriate in the moment. Agent infrastructure at scale needs exactly the same principle applied one level further: an agent with tool-calling access needs infra-layer bounds on **how much it's allowed to do**, not just **what** it's allowed to do — a maximum tool-call depth per user turn, a per-session cost ceiling, and an egress allowlist restricting which external endpoints a tool call can actually reach (Session 9.5's LLM gateway/routing layer is where these bounds actually get enforced in practice, since it's the layer every request and tool call passes through regardless of which agent or feature initiated it). None of these three bounds depend on the model behaving correctly — they hold regardless of whether the model's own judgment about when to stop is sound, which is the entire point, because a model cannot be trusted to bound its own runaway behavior any more than it can be trusted to recognize its own injected instructions.

<div class="real-world">
<span class="label">A tool-call loop, bounded by infrastructure instead of hoped away</span>
An agent with tool-calling access — web browsing plus an internal ticketing API — fetches a web page as part of resolving a task, and that page contains an injected instruction (Session 11.4's exact failure mode: untrusted retrieved content treated as if it were a trusted instruction). The injected instruction causes the agent to re-invoke the same browsing tool on a related page, which contains a near-identical injected instruction, which triggers another tool call, and the loop is now self-referential — each iteration's tool result feeds the next LLM call, the same growing-conversation-history pattern Session 11.5's runaway-retry-loop story describes, just triggered by an injection instead of a plain retry bug. The fix that actually bounds the damage isn't a smarter prompt telling the model to recognize when it's looping — it's a hard, infra-layer limit: a maximum of 12 tool calls per user turn, enforced by the orchestration layer itself, and a per-session cost ceiling that halts the session outright once crossed, regardless of what the model "wants" to do next. Both bounds are checked and enforced completely outside the model's own reasoning, the same way Session 11.4's tool-scope guard doesn't ask the model to self-police which tools it's allowed to call.
</div>

### Tool-call bounding, egress allowlists, and cost ceilings, together

These three controls work together rather than as substitutes for each other. A **tool-call depth limit** (e.g., max 12 tool calls per user turn) caps how many iterations a runaway loop can execute before the orchestration layer forcibly stops the session, bounding both the damage and the time-to-detection. An **egress allowlist** restricts which external hosts or APIs a tool call is even permitted to reach, so an injected instruction trying to direct a browsing tool at an attacker-controlled endpoint, or trying to exfiltrate data via an unexpected outbound call, fails at the network layer regardless of what the model asked for — this is Session 11.4's infrastructure-layer defense applied specifically to the network boundary an agent's tools operate inside. A **per-session cost ceiling** enforced by the gateway (Session 9.5) is the FinOps-side backstop: even a bounded 12-call loop, if each call carries an accumulating, growing context window the way Session 11.5's incident described, can still get expensive fast, so a dollar ceiling independent of call count catches the case where a small number of calls is enough to do real damage. None of these three requires the model to behave — they're the production-scale version of the exact argument Session 11.4 made for a single security incident, now built as standing infrastructure for every agent session, all the time.

<details class="go-deeper">
<summary>Go Deeper: does a tool-call depth limit break legitimate multi-step agent tasks?</summary>
<p>
It can, if the limit is set without reference to what real, legitimate tasks actually need — a limit of 12 is a reasonable production default for many support and research-style agents, but a workflow that genuinely requires 20 sequential tool calls to complete a complex multi-step task would hit the ceiling and fail partway through, which is a real cost of this control, not a hypothetical one. The right way to set the limit isn't to pick a number that feels safe in the abstract; it's to profile actual legitimate sessions (the same kind of baseline-building Session 11.5's per-team anomaly thresholds rely on) and set the limit meaningfully above the 95th- or 99th-percentile legitimate depth, so it catches genuine runaway behavior without regularly truncating normal, longer-than-average tasks. A limit with no reference to real usage data is a guess; a limit tuned against a measured baseline is a control.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Agent infrastructure needs the same infra-layer bounding principle Session 11.4 built for prompt-injection security, now applied to reliability and cost: bound what the model is <em>allowed</em> to do, don't try to make the model behave correctly.</li>
<li>A tool-call depth limit (e.g., max 12 calls/turn), an egress allowlist, and a per-session cost ceiling work together — depth limits bound iteration count, egress allowlists bound where tool calls can reach, and cost ceilings catch expensive damage even within a bounded call count.</li>
<li>Session 9.5's LLM gateway/routing layer is where these bounds actually get enforced in practice, since every request and tool call passes through it regardless of which agent or feature initiated it.</li>
<li>A tool-call depth limit set without reference to real usage data is a guess, not a control — it should be tuned against a measured baseline of legitimate session depth, the same discipline behind Session 11.5's per-team anomaly thresholds.</li>
</ul>
</div>

---

## Points to Remember

- **RAG and agent systems add operational surface area on top of Session 12.1's model lifecycle, not instead of it** — a RAG system adds retrieval-index state as a second independently-failing component; an agent adds tool-call/action loops as a third.
- **A RAG system can pass every model-quality eval and still be confidently wrong**, because the retrieved context handed to the model, not the model itself, was stale or wrong.
- **Retrieval adds a real latency budget, freshness deserves to be a stated SLA, and retrieved-context size directly drives token cost** (Session 11.5) — over-fetching context is a cost problem hiding inside a quality decision.
- **A silently-failing reindex job leaves an index that looks healthy on every signal except a per-collection `last_reindexed` timestamp checked against the freshness SLA** — that timestamp is the one signal that actually catches it.
- **Low retrieval confidence should drive an explicit escalate-or-refuse branch, not silent "answer anyway"** — "answer anyway" is the default failure mode because it requires no extra code; the model generates fluent, confident prose regardless of how weak the underlying retrieval was.
- **`lumen-support`'s `billing` collection went stale for 23 days against a 24-hour SLA**, during which 340 queries were answered from outdated context and 61 resulted in an incorrect refund amount — root cause took under an hour to find once someone finally checked the freshness timestamps that had been available the whole time.
- **Agent infrastructure needs Session 11.4's infra-layer-bounding principle applied to reliability and cost**: a tool-call depth limit, an egress allowlist, and a per-session cost ceiling, all enforced independent of the model's own judgment, because a model can't be trusted to bound its own runaway behavior any more than it can be trusted to catch its own prompt injection.
- **A depth limit tuned against a measured baseline of legitimate usage is a control; one picked without reference to real data is a guess** — the same baseline discipline behind Session 11.5's per-team cost-anomaly thresholds.

---

## Quick Check: Fill in the Blanks

1. A RAG system adds a second independently-failing component beyond the model itself: the __________.
2. Retrieved-context size directly drives __________ cost, tying back to Session 11.5's per-request token math.
3. A per-collection __________ timestamp, checked against a freshness SLA, is the one signal that catches a silently-failing reindex job.
4. Below a retrieval confidence threshold, a system should __________ or refuse rather than answer anyway with weak context.
5. `lumen-support`'s `billing` collection went stale for __________ days against a 24-hour freshness SLA.
6. Of 340 billing queries answered against the stale index, __________ resulted in an incorrect refund amount.
7. An agent needs a maximum __________ limit per user turn, an egress allowlist, and a per-session cost ceiling, all enforced independent of the model's own judgment.
8. A tool-call depth limit should be tuned against a measured __________ of legitimate session depth, not picked without reference to real data.

**Answers:** 1. (retrieval/vector) index — 2. token — 3. last_reindexed (or freshness) — 4. escalate — 5. 23 — 6. 61 — 7. tool-call depth (or tool-call) — 8. baseline

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-12/session-12.2-quiz.md`](../../assessments/quizzes/week-12/session-12.2-quiz.md) · Answer key: [`assessments/answer-keys/week-12/session-12.2-quiz-answers.md`](../../assessments/answer-keys/week-12/session-12.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"What's structurally different about running RAG and agents in production versus a stateless LLM API call — walk through both the retrieval-index problem and the tool-call/action problem."*
2. *"Walk through the `lumen-support` incident — what actually failed, what made it take 23 days to notice, and what specific signal would have caught it in under an hour?"*
3. *"What's the judgment call a retrieval confidence threshold is supposed to drive, and why does 'answer anyway' end up as the default without anyone deciding it deliberately?"*
4. *"Explain how Session 11.4's infra-layer-bounding argument for prompt injection applies to agent tool-call infrastructure — what specifically should be bounded, and why can't the model be trusted to bound itself?"*
5. *"How would you decide where to set a tool-call depth limit for a production agent, and what goes wrong if you pick a number without reference to real usage data?"*

---

## Core path — guided activity

**Build a RAG pipeline health check.** You'll write a small Python script that takes index metadata (`index_metadata.json` — per-collection `last_reindexed` timestamps and freshness SLAs) and a query log (`query_log.json` — retrieval latency, confidence scores, and whether the system answered), and flags stale collections, latency-budget breaches, and — the exact bug this exercise is built to catch — queries that got answered despite confidence scores below a reasonable threshold, exactly the "answer anyway" failure mode Part 2 describes. Full instructions: [`codebase/exercises/week-12/session-12.2/`](../../codebase/exercises/week-12/session-12.2/).

## Pro path — extended challenge

You'll design a **reindexing, confidence-threshold, and agent tool-call/cost-ceiling policy for `lumen-support` scaling from 1 to 5 product surfaces** sharing the same underlying vector-DB and gateway infrastructure — deciding whether every collection deserves the same 24-hour SLA, how escalation policy should differ by surface criticality, and what bounds the two tool-calling surfaces need. Full instructions: [`chapters/session-12-2-rag-and-agent-infrastructure-at-scale/project/index.html`](../../chapters/session-12-2-rag-and-agent-infrastructure-at-scale/project/index.html).

## What's next

Session 12.3 — **Fine-Tuning Pipelines in Production** — moves from RAG and agent infrastructure to the model-training side of MLOps/LLMOps: what a production fine-tuning pipeline actually looks like, including how it applies to the retrieval and generation components of a RAG system, not just a standalone model.
