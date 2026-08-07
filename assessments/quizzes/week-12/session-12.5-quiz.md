# Session 12.5 Quiz: Model Retirement & Deprecation

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.5-quiz-answers.md`](../../answer-keys/week-12/session-12.5-quiz-answers.md).

---

**Q1. (Multiple choice)** What's the precise difference between a model that is "deprecated" and one that is "retired"?

A. "Deprecated" and "retired" mean the same thing; teams just use different words for it
B. Deprecated means superseded but still deliberately reachable (a rollback window, an unmigrated consumer); retired means no longer served anywhere and verified as such — a claim about infrastructure, not intent or elapsed time
C. Deprecated applies to models still in training; retired applies to models that have shipped
D. A model becomes retired automatically once its announced sunset date passes

---

**Q2. (Short answer)** Explain the difference between a "known consumer" and an "audited consumer," and why the two lists usually agree — which is exactly what makes the disagreement dangerous when it happens.

---

**Q3. (Fill in the blank)** Tracing `revenue-forecast-dashboard`'s outage back to `pricing-model-v2` took __________ hours and 20 minutes; the zombie traffic from `legacy-batch-pricing-job` ran for __________ days post-shutdown, totaling roughly __________ requests.

---

**Q4. (Scenario)** `vertex-analytics`'s platform team announced `pricing-model-v2`'s retirement via Slack, gave two weeks' notice, and shut down the serving endpoint on schedule. A post-incident dependency audit found 4 real consumers against only 2 the team had known about going in. Explain the two distinct failures this incident is built from, and why they require two different fixes rather than one.

---

**Q5. (Multiple choice)** Why does "the announced sunset date has passed" not prove a model has actually been decommissioned?

A. Sunset dates are always set incorrectly by the platform team
B. The date passing is a claim about a plan; verified decommission is a claim about infrastructure — stopping active development on a model is not the same as tearing down its serving capacity, which is exactly what let `pricing-model-v2` keep serving traffic for 11 days after its sunset date
C. Models automatically redeploy themselves after being shut down
D. Sunset dates only apply to models still under active development

---

**Q6. (Short answer)** Name the five pieces of a real deprecation process, and explain why data retention/deletion has to be tracked on its own separate timeline rather than folded into the decommission step.
