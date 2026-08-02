# Policy Worksheet: Cache-Threshold and Quota-Exhaustion Policy

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — The quota-exhaustion response policy

`growth` is at 2,800/5,000 tokens. The pending request (`r7`, `"capability"`,
2,600 tokens) would push it to 5,400 — 400 over budget.

1. **What should happen to `r7` specifically** — hard reject, degrade to a
   cheaper model, or queue for the next window? ___FILL_ME___. Justify your
   choice given that `r7` is tagged `"capability"`, not `"cost"`.
2. **General rule for `"capability"`-tagged requests that would exceed
   quota** — rule: ___FILL_ME___. Is degrading a `"capability"` request to a
   cheaper model ever safe, given that the caller specifically asked for
   capability, not cost-optimization? Justify.
3. **General rule for `"cost"`-tagged requests that would exceed quota** —
   rule: ___FILL_ME___. Does your answer differ from question 2, and if so,
   why does the priority tag change which response is appropriate?
4. **Does the answer change based on how far over budget the request would
   push the team?** A request that would push usage to 101% of budget is a
   different case than one that would push it to 300% of budget —
   ___FILL_ME___. Should there be a magnitude-based rule, or does priority
   tag alone decide it regardless of how far over the request would go?

## Part 2 — The semantic-cache similarity-threshold policy

Look at `semantic_cache_log.json`'s eight pairs before answering. Notice
that similarity score alone does not cleanly separate safe matches (`c1`,
`c3`, `c4`, `c7`) from unsafe ones (`c2`, `c5`, `c6`, `c8`) — c4's 0.89 is
safe, while c6's higher 0.90 is not.

1. **Pick a single similarity threshold, if you were forced to pick exactly
   one number for all traffic** — threshold: ___FILL_ME___. Using this
   log's 8 pairs, count how many safe matches your threshold would
   correctly admit, and how many unsafe matches it would incorrectly admit
   too. Is a single global threshold actually defensible given this data?
2. **Design something better than a single global threshold.** Should the
   threshold vary by prompt category (e.g., contract/legal language vs.
   casual internal questions)? Should certain categories skip semantic
   caching entirely and only use exact-match? ___FILL_ME___. Use `c2`,
   `c5`, and `c8` (all contract/legal-adjacent, all unsafe despite high
   similarity) to justify your design.
3. **What additional signal, beyond the similarity score itself, could
   reduce the error rate your chosen policy still has?** ___FILL_ME___.
   Consider: a second, cheaper LLM call that judges whether the cached
   answer actually still applies before serving it; logging near-threshold
   hits for periodic human review; something else.

## Part 3 — Tying the two policies together

1. Both policies in this project involve a trade-off between cost/latency
   savings and the risk of a wrong or degraded outcome. State, in your own
   words, what principle should govern which side of that trade-off wins
   when the two are in tension — ___FILL_ME___.
2. If you had to choose only one of the two policies to get right on day
   one of a new gateway, which would you prioritize, and why?
   ___FILL_ME___.
