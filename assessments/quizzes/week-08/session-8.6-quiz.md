# Session 8.6 Quiz: Week 8 Lab — Mini Build Day

Six questions, mixed format, drawing across all five of this week's topics. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A canary at 5% traffic has served only 47 requests, all of which succeeded, with an eval score comfortably above baseline. What should `gitops_canary_controller.py`'s `evaluate_health_signal` return?

A. `trusted=True, healthy=True` — the metrics look great, so promote confidence is warranted
B. `trusted=False, healthy=False` — the sample is too small to trust either way, regardless of how good it looks
C. `trusted=True, healthy=False` — good-looking metrics on a small sample should still be treated as a rollback signal, to be safe
D. It depends on whether `error_rate` or `eval_score` is checked first

---

**2. (Short answer)** This session's `desired_state.json` and `observed_metrics.json` are deliberately two separate files rather than one combined file. Explain the design judgment behind keeping them separate, tying your answer back to Session 8.3's declared-vs-observed distinction.

---

**3. (Scenario)** A canary reaches its ramp's final step (`100`) with healthy, trusted metrics. Explain, concretely, what `build_next_desired_state` has to change beyond just setting `canary_traffic_pct` to `100` — and what would be wrong with a version of the function that only updated that one field.

---

**4. (Multiple choice)** Why does `gitops_canary_controller.py` write its decision to a new file (`desired_state.next.json`) rather than overwriting `desired_state.json` in place?

A. Overwriting the input file would be a Python syntax error
B. It mirrors a real GitOps workflow, where a reconciliation decision becomes a proposed next commit — possibly reviewed before merging — rather than a silent in-place mutation of the source-of-truth file
C. `desired_state.json` is read-only by convention in every exercise in this repo
D. It has no real reason; it's an arbitrary implementation choice

---

**5. (Short answer)** Explain why `ROLLBACK` sets `canary_traffic_pct` to `0` but deliberately leaves `canary_version` in the desired-state file rather than clearing it, the way `PROMOTE` clears it. What's the actual difference between these two situations that justifies treating the field differently?

---

**6. (Scenario)** A teammate's implementation of `evaluate_health_signal` checks `error_rate` and `eval_score` first, and only checks `sample_size` afterward, as one more condition among several. Using this session's "done well vs. done technically" framing, and Session 8.5's own reasoning: why does the *order* of these checks matter, not just whether all three checks eventually run?

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-08/session-8.6-quiz-answers.md`](../../answer-keys/week-08/session-8.6-quiz-answers.md)*
