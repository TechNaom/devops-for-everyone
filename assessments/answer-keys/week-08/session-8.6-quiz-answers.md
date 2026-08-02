# Session 8.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

47 requests is far below any reasonable `min_sample_size` threshold, and Session 8.5's core
judgment call applies directly: a small sample can't be trusted to prove health any more reliably
than it can prove a regression, no matter which direction it happens to point. The correct
response is to treat the signal as untrustworthy (`trusted=False`) and not even evaluate
`healthy` meaningfully — not to lean on it because it happens to look good (A), and not to treat a
good-looking small sample as an automatic rollback signal either (C, which overcorrects into the
opposite mistake). D is a distractor; the order of checks matters for *design* (sample size must
be checked first), but it doesn't change what the correct verdict is for this specific scenario.

---

**2. Grading guidance — look for:**

- The core point: `desired_state.json` represents what Git *declares* should be true — a claim
  about intent — while `observed_metrics.json` represents what's actually happening in the real
  world (simulated here, but standing in for a real observability feed). Session 8.3 built this
  exact distinction as the foundation of GitOps: reconciliation only makes sense as a concept if
  "declared" and "observed" are two genuinely separate sources that can disagree with each other.
- A strong answer notes that merging them into one file would make it structurally impossible to
  represent drift or disagreement at all — there'd be nothing to reconcile, because there'd only be
  one file's opinion instead of two independent ones being compared.
- Full credit requires connecting the file split back to Session 8.3's declared-vs-observed
  principle by name, not just noting that the files "have different information."

---

**3. Answer:**

Beyond `canary_traffic_pct = 100`, `build_next_desired_state` must also set `stable_version` to
what was previously `canary_version`, and clear `canary_version` (set it to `None` or remove it) —
because reaching 100% healthily doesn't just mean "all traffic goes to the canary now," it means
the canary formally *becomes* the new stable version and there's no canary in flight anymore. A
version that only updates `canary_traffic_pct` would leave the file internally contradictory:
according to the file, 100% of traffic goes to a version still labeled `"canary_version"`, while
`"stable_version"` still names the old version nobody is actually serving anymore. Anyone reading
that file later — a teammate, another tool, an audit — would have no way to tell, from the file
alone, that the rollout actually finished.

Grading guidance: full credit requires naming both fields that need to change (`stable_version`
and `canary_version`), not just noting "more than the traffic percentage."

---

**4. Answer: B**

Writing to a new file rather than overwriting the input mirrors how a real GitOps workflow treats
a reconciliation decision: as a proposed next state — a commit that might be auto-merged for a
low-risk action or reviewed by a human before merging for a consequential one — not a silent,
unreviewable in-place mutation of the file everything else treats as authoritative. A, C, and D are
all false: there's no syntax constraint against overwriting a file in Python, no read-only
convention stated or implied anywhere else in this repo's exercises, and the choice is deliberate
design, tied directly to how a real GitOps controller's output is actually consumed.

---

**5. Grading guidance — look for:**

- The core distinction: a `PROMOTE` means the canary *succeeded* and is being formally elevated to
  replace the old stable version — at that point, "canary" is no longer a meaningful label for
  what's serving 100% of traffic, so clearing `canary_version` reflects reality. A `ROLLBACK` means
  the canary *failed* and traffic is being pulled back to the existing stable version — but the
  fact that a specific version was tried, and specifically why it was rolled back, remains
  genuinely useful information (for a postmortem, for deciding whether to try a fixed version
  later, for an audit trail) that clearing the field would destroy for no benefit.
- A strong answer frames this as "erasing a fact" (bad, for ROLLBACK) versus "the field no longer
  describes anything real" (fine, for PROMOTE) — not just "one clears it and one doesn't" as a rule
  to memorize.
- Full credit requires explaining the actual difference in what each action represents, not just
  restating which fields each branch touches.

---

**6. Grading guidance**

- **Why order matters, not just whether all checks run:** if `sample_size` is checked *after*
  `error_rate` and `eval_score`, a small-sample scenario has already been evaluated against the
  quality thresholds by the time the sample-size check runs — and depending on how the function is
  structured, that intermediate "quality check passed/failed" result can leak into the final
  decision even if the sample-size check is supposed to override it. The whole point of checking
  sample size *first*, with an early return, is that it's structurally impossible for an
  untrustworthy sample's quality numbers to influence the decision at all — they're never even
  examined.
- **Connecting to Session 8.5:** `ramp_decider.py`'s `decide_step` follows exactly this
  first-check-short-circuits pattern — `check_sample_size` runs first, and if it fails, the
  function returns immediately with `HOLD`, never calling `check_quality_metrics` at all. That's
  not a stylistic choice; it's what makes "a small sample can't prove anything either way" an
  actual guarantee in the code, rather than a comment describing an intention the code doesn't
  enforce.
- **The "done well vs. done technically" angle:** a version that checks all three conditions and
  combines them with boolean logic might "pass" on every test file where the *conclusion* happens
  to come out the same — but it would be one refactor away from a bug where a small sample's
  favorable-looking numbers get counted toward a decision they should have been excluded from
  entirely. Order-dependent short-circuiting is the difference between a check that's structurally
  guaranteed and one that's merely usually true.

Full credit requires explaining the short-circuiting mechanism specifically (not just "check
sample size too"), and referencing Session 8.5's `ramp_decider.py` as the precedent this session's
controller is generalizing.
