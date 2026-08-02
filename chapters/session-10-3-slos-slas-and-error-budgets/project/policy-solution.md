# Policy Solution: SLIs, SLOs &amp; an Error-Budget Policy for `docs-assistant`

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific thresholds; what should match is the
*shape* of the reasoning: quality has more than one failure mode, a
service with multiple SLIs needs a combined policy that doesn't let a
healthy SLI mask an exhausted one, and an emergency fix is a genuinely
different case from a routine change, not an exception to wave away.

## Part 1 — SLI/SLO design

1. **Groundedness alone isn't enough.** A response can be perfectly
   grounded in the retrieved documentation and still be a real reliability
   failure for a different reason: it can be *unsafe* — hostile, contain
   personal data it shouldn't repeat, or otherwise trip a content-safety
   concern — independent of whether it accurately reflected the source
   docs. Groundedness measures "did it say something the documentation
   actually supports"; safety measures "should it have said this at all,"
   which is a genuinely different question a groundedness check structurally
   cannot answer.
2. **A second quality SLI: percentage of responses that don't trigger the
   safety filter**, measured as a ratio the same way groundedness is. A
   reasonable target is something like 99.5% — stricter than the 97%
   groundedness target, because a safety-filter trip is a more severe,
   less tolerable failure per occurrence than an ungrounded-but-harmless
   answer, and the budget math should reflect that asymmetry directly: a
   99.5% target over 30 days allows only 216 minutes of "unsafe-response
   time," a much tighter budget than groundedness's 1,296 minutes, on
   purpose.
3. **The window can reasonably stay 30 days for both**, for consistency
   and because both SLOs need enough incident history in the window to be
   statistically meaningful — a much shorter window (say, 3 days) would
   make the budget noisy and prone to false "exhausted" verdicts from a
   single bad afternoon of eval failures. What *should* differ is
   detection latency, not the measurement window itself: groundedness and
   safety regressions should ideally be caught by automated eval runs
   within hours, not discovered only at the end of the 30-day window when
   it's too late to react within the same period.

## Part 2 — Error-budget policy thresholds and consequences

1. **Consequences per tier**, reusing `error_budget.py`'s three-tier
   structure:
   - `BUDGET_OK` (≥50% remaining) — ship normally, including riskier
     changes if a team has earned it (see Part 2, point 3).
   - `BUDGET_LOW` (20–50% remaining) — require an extra reviewer sign-off
     on any change that plausibly affects the SLI in question, and flag it
     in the next reliability review; no outright freeze.
   - `BUDGET_EXHAUSTED` (<20% remaining, including negative/overspent) —
     freeze all non-critical changes that plausibly affect that specific
     SLI, and treat the underlying cause as the team's top reliability
     priority until the window resets.
2. **The combined policy follows the *worse* of the SLIs' states, not the
   better one, and not an average.** `docs-assistant`'s availability
   budget being `BUDGET_LOW` doesn't matter if its groundedness budget is
   `BUDGET_EXHAUSTED` — a team that only checked availability this month
   would ship a risky change believing it had 42% of its budget left,
   never noticing the quality budget had almost nothing left at all. This
   is exactly the blind spot `scenario.md` describes: the Core exercise's
   calculator only ever reports one SLI's state at a time, so nothing
   forces anyone to look at both together unless the *policy*, not the
   script, requires it. A real release-readiness check for
   `docs-assistant` needs to run every SLI's budget and gate on whichever
   one is in the worst state, exactly the way `release_gate.py`
   (Session 8.1) checks every quality gate rather than stopping at the
   first one that passes.
3. **The green-light condition**: a team that has closed out a full 30-day
   window with every SLI at `BUDGET_OK` *and* no incidents that required a
   `BUDGET_LOW`-or-worse response earns explicit permission to take on one
   additional category of risk next window — e.g., promoting a model
   checkpoint with a smaller-than-usual canary period, or shipping a UI
   change without the extra reviewer sign-off `BUDGET_LOW` would otherwise
   require. This has to be written down and specific, or it never actually
   gets used — an unwritten "I guess we could be a little less careful"
   isn't a policy, it's a vibe, and vibes don't survive contact with a
   skeptical reviewer the way a stated, pre-agreed rule does.

## Part 3 — This month's actual decision

1. **The concrete action this week: freeze non-critical changes that
   touch retrieval, prompts, or the model itself, but don't freeze
   everything.** The groundedness budget is genuinely exhausted (9.7%
   remaining) — that's the more severe signal and it should drive the
   headline decision. The availability budget, while not healthy (42.1%),
   isn't in freeze territory on its own. The correct combined action is
   scoped to what's actually broken: block anything that could plausibly
   move the groundedness number further, allow ordinary app-layer and
   infra work to continue with normal review, and open a reliability
   workstream specifically on why two separate quality regressions hit
   the same month.
2. **The UI-prominence change should ship.** It doesn't touch the model,
   retrieval pipeline, or prompt template — the two things responsible for
   the exhausted groundedness budget — and it's a poor match for the
   availability SLI too, since a more prominent widget increases traffic
   volume but doesn't change the service's actual reliability
   characteristics (though it's worth flagging that *more traffic* through
   an availability budget that's already at 42% deserves a quick capacity
   sanity-check, not a full freeze). The policy from Part 2 gates changes
   that plausibly affect the exhausted SLI — this one doesn't, so it isn't
   blocked by that SLI's state.
3. **The emergency prompt-template fix should ship, but only as a
   deliberate, logged exception — not silently, and not just because it's
   labeled urgent.** This mirrors Session 8.1's release-4 case exactly:
   INC-Q2 is itself an active, ongoing quality problem, and delaying a fix
   for it to preserve the already-exhausted budget's "don't touch this
   SLI" rule would mean deliberately continuing to serve worse answers to
   real users while the team waits for the next 30-day window. The
   difference between this and an ordinary change that happens to touch
   prompts is that this fix's *purpose* is reducing the exact harm the
   budget is meant to prevent — but that purpose has to be stated
   explicitly, reviewed by someone who can weigh the trade-off (not just
   whoever's on call), and the fix itself should get the canary/limited
   rollout treatment before full release, precisely because "urgent" and
   "exhausted budget" together is when a mistake compounds fastest, not
   when process should get the loosest.
