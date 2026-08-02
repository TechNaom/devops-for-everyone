# Policy Worksheet: Progressive-Delivery Policy for `support-llm-v3`

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — Shadow-testing phase

1. **How long should the shadow test run, and what should end it?** —
   ___FILL_ME___. Justify your choice: what's the risk of ending it too
   early (too little traffic seen), and what's the cost of running it
   unnecessarily long (delayed release, with zero additional risk to
   users)?
2. **What should the shadow test explicitly check for, beyond "outputs
   look similar overall"?** — ___FILL_ME___. Given Scenario B's hidden
   non-English regression, should the shadow-testing phase itself require
   a minimum representation of known traffic subcategories in its sample,
   or is that unrealistic to guarantee before real canary traffic even
   starts flowing? Justify your answer.

## Part 2 — Canary steps and thresholds

3. **What traffic percentages should the canary ramp use, and why those
   specific steps?** — ___FILL_ME___. Should every step use the same
   `min_sample_size`, or should later, larger-percentage steps require a
   proportionally larger sample before they can promote?
4. **Scenario A: `support-llm-v3` has been sitting at `HOLD` on the 10%
   step for several days because absolute traffic volume to that step is
   low. What should the policy do?** — ___FILL_ME___. Consider at least
   two options: waiting indefinitely versus some kind of time-boxed
   escalation, and justify which one (or what combination) actually keeps
   the team from either shipping on too little data or stalling a release
   forever.

## Part 3 — Rollback triggers

5. **Besides an eval-score floor and a negative-feedback-rate delta, what
   other quality signal (if any) would you add to the rollback trigger for
   `support-llm-v3` specifically, given it's a customer-support product?**
   — ___FILL_ME___. Justify why it's worth tracking as its own trigger
   rather than folding it into the eval score.
6. **Scenario B: the aggregate metrics all pass, but a 3%-of-traffic
   subcategory has a severe hidden regression. Does your policy require
   segmented/stratified metrics before a step can promote, and if so, at
   what minimum per-segment sample size?** — ___FILL_ME___. What happens
   if a known subcategory is too rare to ever reach a trustworthy sample
   size within a normal canary step — does the policy accept the blind
   spot, extend the step's duration specifically to gather that segment's
   data, or something else?

## Part 4 — General rules that generalize past this scenario

7. **State a rule for how your policy should scale to a future model
   version with a completely different set of known traffic
   subcategories** (not just English/non-English — imagine
   product-support vs. billing-support queries, or free-tier vs.
   enterprise users) — ___FILL_ME___. Does your Part 3 answer already
   generalize, or does it only work because this scenario's subcategory
   happened to be language?
8. **`ramp_decider.py` will never see a `_segment_breakdown` field like the
   one in `scenario-b-subcategory-regression.json` unless someone changes
   it. Is that a code problem, a policy problem, or both?** —
   ___FILL_ME___. What's the minimum change needed to the metrics pipeline
   itself (not just the policy document) before a segmented rollback
   trigger like the one you designed in Part 3 could actually run?
