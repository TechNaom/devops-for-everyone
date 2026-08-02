# Policy Solution: Cache-Threshold and Quota-Exhaustion Policy

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific numbers; what should match is the
*shape* of the reasoning: quota exhaustion needs a response that depends on
what the request actually needs, not a single fixed action, and a semantic
cache's similarity score alone is not a sufficient safety mechanism for
every category of prompt.

## Part 1 — The quota-exhaustion response policy

1. **`r7` specifically: hard reject, not degrade.** `r7` is tagged
   `"capability"` — the caller explicitly asked for frontier-model
   reasoning because the task needs it (drafting a sensitive customer-facing
   apology to VIP customers over a shipping delay is exactly the kind of
   task where a cheaper, less capable model is more likely to produce
   something tone-deaf or factually sloppy). Silently degrading it to a
   cheaper model doesn't fail loudly — it produces a worse answer that
   looks like a normal answer, which is worse than an explicit rejection
   the caller can see and react to.
2. **General rule for `"capability"` requests exceeding quota: hard reject
   or queue, never silently degrade.** Degrading a request tagged
   `"capability"` breaks the contract the priority tag itself makes — the
   caller said "I need this specific capability level," and silently
   substituting a cheaper model violates that without telling anyone. If
   the task can tolerate a delay, queuing for the next window is better
   than an outright reject; if it can't (a live, time-sensitive interaction
   with a user), reject and let the caller decide what to do next — but
   never *quietly* swap in a lower-capability model for a request that
   explicitly asked not to be cost-optimized.
3. **General rule for `"cost"` requests exceeding quota: degrading is
   reasonable, if a cheaper model still exists to degrade to.** A `"cost"`
   tag already signals the caller is fine trading some quality for expense
   — degrading further (routing to an even cheaper model, if the routing
   policy has one) is arguably *more* in the spirit of what the caller
   asked for than an outright rejection would be, as long as the degraded
   model can still produce a usable answer for the task. Reject only if
   there's no cheaper model left to degrade to.
4. **Yes, magnitude should matter, layered on top of the priority-tag
   rule, not instead of it.** A request that would push usage to 101% of
   budget is a rounding-error case a team might reasonably want auto-queued
   rather than hard-rejected — the team is very nearly within budget, and
   a short delay costs little. A request that would push usage to 300% of
   budget is a different signal entirely — that's not "nearly done for the
   window," that's "something is badly wrong" (the runaway-retry-loop
   scenario from the lesson's Part 4), and the right response is an
   immediate hard reject plus an alert, not a queue that just delays the
   same runaway traffic by a few minutes.

## Part 2 — The semantic-cache similarity-threshold policy

1. **A single global threshold cannot cleanly separate this log's safe and
   unsafe matches, and that's the point of the exercise, not a data
   artifact to explain away.** Any threshold at or below 0.89 admits `c4`
   (safe) but also admits `c2`, `c5`, `c6`, and `c8` (all unsafe, all
   scoring higher than 0.89) — 1 safe match gained at the cost of 4 unsafe
   matches served. Any threshold above 0.94 excludes every unsafe match but
   also excludes `c3` and `c4` (both safe) — the cache loses real value to
   avoid errors it could have avoided more precisely another way. There is
   no number in between that does meaningfully better: the data shows
   similarity score is a *useful* signal (roughly, higher tends to be
   safer) but not a *sufficient* one on its own.
2. **The threshold should vary by prompt category, and some categories
   should skip semantic caching entirely.** `c2`, `c5`, and `c8` are all
   contract- or legal-language-adjacent prompts ("termination clause,"
   "termination notice," "liability cap") — and all three are unsafe
   despite similarity scores of 0.91–0.94, because legal and contractual
   language is exactly the domain where a small wording difference
   ("termination for cause" vs. "termination without cause") changes the
   correct answer completely, while the embedding model doesn't weight that
   distinction as heavily as it should. The safer design: classify prompts
   into risk categories (a lightweight tag, a keyword/domain classifier, or
   simply which internal tool/team is issuing the request), require a much
   higher threshold — or disable semantic caching entirely, exact-match
   only — for high-stakes categories like legal/contractual/financial
   content, and allow a more permissive threshold for low-stakes categories
   (internal FAQs, casual operational questions) where a near-miss costs
   little.
3. **A second, cheaper verification call on near-threshold hits is the
   strongest additional signal.** For any cache candidate that scores in a
   "gray zone" just above the admit threshold (rather than confidently
   above it), route it through a fast, cheap LLM call that's asked
   specifically "does this cached answer still correctly address this new
   question?" before serving it — cheaper than a fresh full answer, but a
   real check instead of trusting the embedding score alone. Logging every
   near-threshold hit for periodic human review is a good complementary
   practice for tuning the threshold and category rules over time, but it's
   a feedback loop, not a real-time safeguard — it wouldn't have stopped
   `c2`, `c5`, `c6`, or `c8` from being served wrong in the moment.

## Part 3 — Tying the two policies together

1. **The governing principle: when cost/latency savings and correctness
   risk are in tension, the response should depend on how expensive being
   wrong actually is for that specific case, not apply one fixed answer
   everywhere.** A `"cost"`-tagged internal FAQ request degrading to a
   cheaper model is a low-stakes trade; a `"capability"`-tagged customer
   apology or a legal-language cache hit is not — the policy has to be
   sensitive to what's actually being asked and who it affects, which is
   exactly why neither policy in this project should be a single flat rule.
2. **Prioritize the semantic-cache threshold policy first, if forced to
   choose.** A wrong quota decision (reject when queuing was better, or
   vice versa) costs one request a delay or a failure the caller can see
   and react to. A wrong cache decision serves a *plausible-looking, wrong*
   answer with no visible signal to anyone that anything went wrong at all
   — the same "invisible until much later" problem Session 8.1 raised
   about model regressions. An error a system can see and react to is
   safer by construction than an error nobody notices.
