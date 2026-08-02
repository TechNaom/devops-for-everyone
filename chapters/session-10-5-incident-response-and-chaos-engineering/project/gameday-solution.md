# Game-Day Solution: `answer-svc`'s Heavier Rollback Path

This is a reference — full reasoning, not just a checklist. Real teams
could land on slightly different specific numbers or tooling choices; what
should match is the *shape* of the reasoning: the experiment has to be
bounded and observed exactly the way the lesson describes, it has to test
the process (escalation, dashboards, runbook accuracy) and not just the
mechanical rollback, and the resulting runbook has to turn an informal
"~12 minutes, we think" into a documented, decision-backed number.

## Part 1 — The experiment

1. **What failure to inject:** Promote a deliberately-flagged "game day"
   checkpoint to `answer-svc`'s model registry during the scheduled window,
   then trigger the exact same rollback procedure the real incident used —
   reverting to the immediately-prior checkpoint via the deploy tool. This
   is precise on purpose: the goal isn't to simulate *why* a checkpoint
   might be bad (that's a separate, already-understood problem, covered by
   the evaluation gates from Session 8.1's Pro-path project) — it's
   specifically to exercise the *mechanical rollback path itself* under
   realistic conditions, end to end, with the team responding as if it
   were real.
2. **Blast radius:** One canary GPU node, serving a capped 5% of traffic,
   explicitly not the full 4-node pool — real user traffic is involved
   (this needs to be a realistic rehearsal of the actual mechanism, not a
   pure staging simulation, since staging's GPU pool may not match
   production's node count or network path exactly), but capped tightly
   enough that even a worse-than-expected outcome stays contained. The
   other 3 nodes are explicitly excluded and continue serving the
   currently-known-good checkpoint throughout.
3. **Staging first:** Run the identical experiment against a staging GPU
   node first, with no real user traffic at all, specifically to validate
   the experiment's own mechanics (does the deploy tool's rollback command
   even work as expected, is the registry reachable, etc.) before ever
   touching the canary node in production. A mistake in the experiment
   design itself should be caught here, not in production.
4. **Who's watching:** The on-call primary and secondary for `ml-serving`,
   plus the engineer who owns the model registry, all present and actively
   watching dashboards and logs for the full duration — not just informed
   it's happening. Any one of them has explicit, pre-agreed authority to
   call an immediate abort (re-promote the last-known-good checkpoint to
   the canary node) with no need to check with anyone else first — the
   authority has to be real and immediate, not something that requires
   convening a discussion mid-experiment.
5. **The experiment's own rollback plan:** If the canary node's user-facing
   metrics (error rate, latency) degrade beyond a pre-agreed threshold
   during the game day itself, immediately re-promote the last-known-good
   checkpoint to that node and pull it out of the traffic pool entirely
   until it's confirmed healthy — the same mitigate-first instinct the
   lesson argues for in a real incident applies here too, just with an
   extra-cautious trigger threshold since this is deliberately induced.

## Part 2 — What to observe, and what success means

1. **What to measure:** Not just "did the checkpoint reload and did
   latency recover" — the game day should specifically measure: (a) the
   actual, precise duration of the weight-reload step, timestamped from
   both the deploy tool's logs and directly observed; (b) whether the
   *existing* golden-signal dashboards showed anything useful during the
   reload, given the scenario states there's currently no model-registry
   panel at all; (c) whether the on-call primary/secondary escalation path
   worked correctly if simulated as a real page (this doubles as a rehearsal
   of Session 10.5's on-call discipline, not just the technical mechanism);
   and (d) whether the existing generic runbook, followed literally and
   only as currently written, gave the responder enough information to act
   confidently, or left them guessing the way the real incident did.
2. **What "success" means:** Success is **not** "the rollback completed
   with no user-facing impact" — some user-facing impact during the reload
   window is expected and acceptable, precisely because this is a
   controlled rehearsal specifically designed to surface that cost while
   it's cheap to observe. Success means the team walks away with a
   verified, timestamped duration number, a documented list of every gap
   the exercise surfaced (dashboard, runbook, escalation), and enough
   information to make the warm-standby decision deliberately instead of
   by instinct. A game day that "goes smoothly" with nothing learned is a
   wasted exercise, not a good outcome.
3. **Expected gaps, given what's already known to be missing:** The
   dashboard gap (no model-registry panel) should reproduce exactly as it
   did during the real incident — the team should expect to be staring at
   raw logs again unless they've already fixed this before running the
   game day, in which case the game day should confirm the fix actually
   works. The runbook gap should also reproduce: the current generic
   runbook says "roll back via the deploy tool" with no distinction for a
   model-artifact rollback and no expected duration, so a responder
   following it literally should still be caught by surprise by how long
   the process takes, exactly the way the real incident's on-call engineer
   was.

## Part 3 — The runbook update

1. **Expected duration, phrased to prevent panic:** The runbook should
   state a concrete, verified range (e.g., "reverting a model-artifact
   release reloads the previous checkpoint's weights onto GPU nodes; based
   on the [date] game day, this reliably takes 11–13 minutes — this is
   expected and does not indicate the rollback has failed or hung. Do not
   re-trigger the rollback or escalate purely because it's still in
   progress at the 10-minute mark.") The specific number matters less than
   the fact that it's a documented, tested range instead of an unverified
   guess — a responder mid-incident needs to be able to tell "this is
   normal, slow progress" from "this has actually failed" without
   guessing.
2. **The warm-standby decision:** The runbook (or a linked decision
   record) should document the trade-off explicitly: a warm standby
   (keeping the previous checkpoint loaded on a small reserved slice of GPU
   capacity, ready to fail over near-instantly) trades ongoing GPU spend
   for a much shorter mitigation window. Whether that trade is worth it
   depends on what `answer-svc`'s SLO (Session 10.3) can actually absorb —
   if the service's error budget comfortably tolerates an 11–13 minute
   degraded window during a rare model-rollback event, the twelve minutes
   can be accepted and documented as-is; if burn-rate math shows that
   window alone would meaningfully threaten the error budget, that's the
   concrete, SLO-driven justification for spending the ongoing GPU cost on
   a warm standby instead of treating it as a nice-to-have.
3. **If the rollback doesn't fix the problem:** The runbook needs an
   explicit next step for exactly this case, because "the mitigation we
   tried didn't work" is a real, anticipated branch, not an edge case to
   improvise: escalate immediately to the model-registry owner (not just
   the standard secondary) to confirm the reload actually completed
   successfully and pointed at the correct prior version, check whether the
   bad output pattern is actually a model-artifact issue at all versus an
   application-layer or upstream-dependency issue that a model rollback
   was never going to fix, and if neither resolves it within a pre-agreed
   time box, escalate to a full service-level mitigation (e.g., serving a
   cached/fallback response set) rather than continuing to retry the same
   rollback repeatedly.
