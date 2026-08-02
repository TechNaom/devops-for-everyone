# Session 9.6 Quiz: Week 9 Lab — Mini Build Day

Six questions, mixed format, drawing across all five of this week's topics. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** `support-bot` has two registered versions in `model_registry.json`: `v3`
(`eval_score=0.93`, `promotion_status="promoted"`) and `v4` (`eval_score=0.95`,
`promotion_status="staged"`). A request comes in for `support-bot`. What should
`find_promoted_model` return?

A. The `v4` entry — it has the higher eval score, so it's the better model to serve
B. The `v3` entry — it's the one with `promotion_status="promoted"`, regardless of which version scores higher
C. Both entries, letting the gateway pick
D. `None` — since there are two versions, the registry is ambiguous

---

**2. (Short answer)** `route_request` checks the registry (`find_promoted_model`) *before* it
checks the requesting team's quota (`check_team_quota`), never the other way around. Explain the
design judgment behind that ordering — what would be misleading, not just inefficient, about
checking quota first?

---

**3. (Scenario)** `team-mobile` sends a request but has no entry at all in `team_quotas.json`.
Explain what `check_team_quota` should do with this case, and why treating an unconfigured team as
"unlimited quota" would be the wrong default, tying your answer back to Session 9.5's argument
about quota exhaustion being a policy decision.

---

**4. (Multiple choice)** Why does `route_request` mutate `team_quotas` in place — incrementing
`tokens_used` — immediately after deciding to route a request, rather than only at the very end
after all requests are processed?

A. Python requires dictionaries to be mutated immediately after creation
B. So that later requests in the same batch see the updated quota, exactly like a real gateway's running ledger would — otherwise quota enforcement silently under-counts every request after the first
C. It has no real effect either way; the order was an arbitrary implementation choice
D. To avoid a `KeyError` when writing the output file

---

**5. (Short answer)** Explain why `model_gateway_router.py` writes its decisions to
`routing_log.json` and the updated quotas to `team_quotas.next.json`, rather than only printing a
report to the terminal. Tie your answer back to the same design principle Session 8.6's
`gitops_canary_controller.py` used for `desired_state.next.json`.

---

**6. (Scenario)** A teammate's implementation of `find_promoted_model` just returns
`registry["models"][0]` whenever any entry matches `model_name`, without checking
`promotion_status` at all. Using this session's "done well vs. done technically" framing: on what
kind of registry data would this teammate's version "pass" anyway, and what's the actual risk it
introduces the first time a model has a `staged` or `retired` version listed before its `promoted`
one?

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-09/session-9.6-quiz-answers.md`](../../answer-keys/week-09/session-9.6-quiz-answers.md)*
