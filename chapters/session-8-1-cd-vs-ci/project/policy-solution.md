# Policy Solution: Promotion Gates for a Model-Serving Release Pipeline

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific thresholds; what should match is the
*shape* of the reasoning: app-layer and model-artifact changes need
different gates, quality regressions need a direction-sensitive rule
rather than a flat pass/fail, and an urgent safety fix is a genuinely
different case from an ordinary regression, not an exception to wave away.

## Part 1 — Per-release decisions

| Release | Decision | Why |
|---|---|---|
| 1. App-layer routing bug fix, prod | **NEEDS_APPROVAL** | This is exactly what the existing checker already gets right — tests pass, coverage clears the bar, scan is clean, and `prod` requires a human sign-off regardless. Nothing about this release needs a different gate than what `release_gate.py` already applies. |
| 2. Model checkpoint, eval -0.6%, prod | **BLOCK** | A negative `eval_score_delta` on a `prod`-bound model release is a real quality regression, not a cosmetic one — the model would answer real users measurably worse than what's currently serving. `NEEDS_APPROVAL` (what the unmodified checker outputs) implies "this just needs a human's sign-off," which understates the problem: the artifact itself needs to be fixed or explained, not just approved. |
| 3. Model checkpoint, eval +1.2%, not canary-tested, prod | **BLOCK — canary required first** | The quality signal is good, but `is_canary_tested: false` means this checkpoint has never seen real production traffic yet — an improved score on a held-out benchmark doesn't guarantee the same result against live traffic patterns the benchmark didn't cover. This is a "not ready yet," not a quality failure — canary first, then re-evaluate for promotion. |
| 4. Model checkpoint, eval -2.1%, urgent safety fix, prod | **NEEDS_APPROVAL, with an explicit override reason attached** | This is the hard case on purpose. A -2.1% regression would BLOCK under the rule from release 2 — but this release exists specifically to fix a harmful-output bug, and delaying it to preserve benchmark score is very plausibly the wrong trade. The right answer isn't "ignore the regression" or "block it like any other" — it's a distinct path: require a human (ideally someone who can weigh safety against quality, not just an on-call engineer) to explicitly acknowledge the regression and approve it *for this specific reason*, logged as an override rather than silently passing the normal gate. |
| 5. App-layer logging-only change, prod | **NEEDS_APPROVAL** | Same reasoning as release 1 — an app-layer change that clears the existing three gates gets the existing policy's verdict. Nothing about a logging-only change changes that. |
| 6. Model checkpoint, eval -0.3%, staging | **NEEDS_APPROVAL, not ALLOW** | This is the release the unmodified checker gets most wrong. `staging`'s policy has no approval requirement because it was designed for low-stakes app-layer changes — but a model-artifact release, even to staging, is the first real signal of a regression, and letting it through with zero human visibility means the team's first chance to catch a bad checkpoint before prod is silently skipped. This doesn't mean staging needs `prod`-level strictness — it means the *type of change*, not just the *environment*, should influence whether approval is required. |

## Part 2 — General rules

1. **App-layer changes passing the existing three gates: no additional
   rule needed.** `eval_score_delta` and `is_canary_tested` are
   model-artifact-specific fields — they shouldn't even be evaluated for
   an app-layer release, and a policy engine should key its extra checks
   off a `change_type` field (`"app"` vs. `"model"`) rather than trying to
   apply model-specific logic universally. Forcing every release through
   identical rules regardless of what's actually changing is exactly the
   mistake blurring CI and CD into one undifferentiated process makes at a
   different layer.
2. **Model-artifact release with negative `eval_score_delta`: BLOCK by
   default, with a magnitude-aware exception path.** A small, genuinely
   negligible regression (say, within normal benchmark noise — a specific
   number should come from whatever variance the eval benchmark actually
   has, not an arbitrary guess) could reasonably be a `NEEDS_APPROVAL`
   rather than a hard `BLOCK`, but the default posture should assume
   regression matters, because the cost of shipping a quietly worse model
   is asymmetric with the cost of a delayed release — one is invisible for
   days, the other is an annoyance measured in hours. This is exactly why
   a *direction-sensitive* rule (negative vs. positive) beats a flat
   pass/fail threshold: the sign of the change carries most of the signal.
3. **`is_canary_tested: false` on a model-artifact release targeting
   `prod`: BLOCK — canary required first, with one narrow exception.** The
   exception is release 4's shape specifically: an urgent safety fix where
   the cost of delay (continuing to serve harmful output) plausibly
   outweighs the cost of skipping canary. That exception should never be
   silent or automatic — it should require the same kind of explicit,
   logged human override described in Part 1's release 4 decision, not a
   rule that quietly waives canary testing whenever someone labels a
   release "urgent."
4. **Releases targeting `staging`: require approval when `change_type` is
   `"model"`, keep the existing permissive policy when it's `"app"`.**
   `staging` is allowed to stay permissive for app-layer changes because
   that's specifically what staging is *for* — a low-cost place to catch
   problems before prod, for changes ordinary tests already cover well.
   A model-artifact release is different: its first real signal of quality
   trouble is exactly the kind of thing staging exists to catch, so
   letting it through with zero human visibility defeats the purpose of
   having a staging gate at all for that category of change.

## Part 3 — The checker's blind spots

1. **No, it is not safe to leave `eval_score_delta` and
   `is_canary_tested` unclassified.** `release_gate.py`'s three quality
   gates were built for, and only cover, ordinary application code where
   "tests passed" is a meaningful correctness signal. Neither field is
   even read by the existing script — which means a genuinely regressed
   model checkpoint gets exactly the same verdict as a completely safe
   logging change, purely because the checker was never told those fields
   exist. That's not a hypothetical gap — release 2's `NEEDS_APPROVAL` and
   release 6's outright `ALLOW` are the concrete, current consequence of
   leaving it unclassified.
2. **The rule needs to be direction-sensitive with a magnitude
   consideration, plus a distinct, explicit override path for cases like
   release 4 — not a flat threshold and not a silent exception.** A flat
   threshold ("block if `abs(eval_score_delta) > X`") would wrongly BLOCK
   release 3's +1.2% improvement, which isn't the problem at all — the
   sign matters, not just the magnitude. And treating "urgent" as an
   automatic bypass would mean any release labeled urgent skips the
   canary and regression checks entirely, which defeats the purpose of
   having them — the override needs to require a specific human decision,
   attached to a specific stated reason, logged as a deliberate exception
   rather than folded into the normal automatic path. The goal isn't zero
   regressions ever — it's that regressions never ship silently, and that
   the one case where shipping a regression is the right call is a
   decision someone actually made on purpose.
