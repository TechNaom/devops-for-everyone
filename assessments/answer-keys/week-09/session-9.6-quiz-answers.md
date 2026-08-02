# Session 9.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

`promotion_status` is the field that determines whether a version is safe to serve, not
`eval_score`. `v4` scoring higher than `v3` doesn't make it production-ready — it's still
`"staged"`, meaning it hasn't cleared whatever gate a real platform team requires before a version
serves real traffic. A is the "done technically" trap this session is built around: picking the
best-looking number instead of checking the actual gate. C is a distractor — the registry should
return exactly one production-ready version, or none, not multiple candidates for the gateway to
guess between. D is wrong: two versions existing for one model name is normal (an old promoted
version, a new staged one being evaluated) — it's not an ambiguity, it's the registry doing its job.

---

**2. Grading guidance — look for:**

- The core point: if quota were checked first, a request against a model with no promoted version
  at all could still come back "quota OK" — which is true but irrelevant, since there's nothing to
  route the request to regardless. Checking the registry first means a registry gap is reported as
  what it actually is (no production-ready model registered), not buried behind a quota check that
  never should have run.
- A strong answer also notes the reverse risk: if quota were checked first and *failed*, the
  rejection reason would say "quota exceeded" even on a request that also had no promoted model to
  serve — masking a registry gap that a platform team needs to know about, behind a quota problem
  that's a separate, unrelated issue.
- Full credit requires explaining that the ordering isn't just about saving a wasted quota lookup
  (efficiency) — it's about making sure the REASON reported for a rejection is the actual, most
  fundamental reason, not whichever check happened to run first.

---

**3. Grading guidance — look for:**

- The core point: an unconfigured team must be treated as "not allowed," not "unlimited" —
  quota enforcement has to fail closed. Session 9.5 argued that quota exhaustion (and, by
  extension, quota absence) has to be a clear, explicit policy decision with a real response, not a
  silent failure — an unconfigured team silently being allowed unlimited tokens is exactly the
  silent-failure shape that argument warns against, just triggered by missing configuration instead
  of an exhausted quota.
- A strong answer notes the practical risk concretely: any new team, or any typo in a team name,
  would otherwise get unlimited gateway access by default — the opposite of what a quota system is
  for.
- Full credit requires naming "fail closed" (or equivalent reasoning) explicitly, not just stating
  the rule without explaining why the alternative is dangerous.

---

**4. Answer: B**

Mutating `team_quotas` immediately, in place, is what makes the simulation an actual running
ledger instead of a one-shot check performed independently per request. If `req-001` and `req-004`
both belong to `team-checkout` and are processed in the same batch, `req-004`'s quota check has to
see `req-001`'s tokens already consumed — otherwise two requests that together exceed the team's
quota could both be approved independently, each only checked against the *original* quota. A, C,
and D are all false: Python has no such mutation-timing requirement, the ordering has a real and
specific effect (correct enforcement across a batch vs. silent under-enforcement), and there's no
`KeyError` risk connected to when the mutation happens.

---

**5. Grading guidance — look for:**

- The core point: writing `routing_log.json` and `team_quotas.next.json` to disk mirrors exactly
  the principle `desired_state.next.json` embodied in Session 8.6 — the tool's real output is the
  artifact something else (a billing system, an audit process, the next batch's starting quota
  state) would actually consume, not a transcript that only exists in whoever happened to be
  watching the terminal when it ran.
- A strong answer notes the concrete consequence of skipping this: a gateway that only prints
  "ROUTED" to stdout has decided to serve a request but left no durable record that the team's
  quota was actually consumed — the next run (or the next request in the same batch, if quota
  weren't tracked as an artifact) would have no way to know that consumption happened.
- Full credit requires naming the 8.6 parallel by name or by clearly describing the same underlying
  principle (a printed verdict isn't the same as a durable, reusable artifact).

---

**6. Grading guidance**

- **When it "passes" anyway:** on any registry file where each model's `promoted` version happens
  to be listed first (which is true of most small, hand-built test files, including the ones a
  teammate might write while developing), `registry["models"][0]` matching `model_name` returns the
  correct entry purely by coincidence of ordering — the function looks correct because the test
  data doesn't happen to exercise the bug.
- **The actual risk:** JSON arrays have no guaranteed meaningful order, and this session's own
  `model_registry.json` lists `support-bot`'s `"retired"` `v2` before its `"promoted"` `v3` — a
  registry that's been through even one promotion cycle is likely to have an older, non-promoted
  entry listed first. A version of `find_promoted_model` that ignores `promotion_status` entirely
  would silently route production traffic to a retired or staged model the moment the data isn't
  conveniently ordered — exactly the kind of bug that "passes" in every quick test and fails
  silently (no crash, no error, just the wrong model quietly serving real requests) the first time
  it meets real data.
- **The "done well vs. done technically" angle:** a function that happens to produce the right
  answer on today's test file isn't the same claim as a function that's actually checking the right
  condition — the registry's `promotion_status` field exists specifically so this decision doesn't
  depend on array ordering, and a correct implementation has to actually read it.

Full credit requires identifying that the bug is invisible on ordering-friendly test data
specifically, and naming the concrete risk (silently serving a non-promoted version) rather than
just saying "it might break."
