# Policy Solution: Progressive-Delivery Policy for `support-llm-v3`

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific numbers; what should match is the
*shape* of the reasoning: shadow testing and canary each need explicit
exit criteria, sample-size floors need a time-boxed escalation path rather
than an indefinite hold, and a single blended metric per canary step is
not automatically sufficient just because it clears its own threshold.

## Part 1 — Shadow-testing phase

**1. Duration and end condition.** Shadow testing should run until it has
collected a minimum sample size *per known traffic subcategory* — not just
an aggregate minimum — or a fixed maximum duration (say, 5–7 days) is
reached, whichever comes first. Ending on aggregate volume alone is exactly
how Scenario B–style regressions get missed at the shadow stage too: a
subcategory that's 3% of traffic might clear an aggregate sample-size floor
in hours while never accumulating enough of its own data to say anything
reliable. The cost of running it longer is bounded (pure delay, zero
additional user risk) — so where there's genuine doubt, erring toward
"longer" is close to free; erring toward "shorter" risks shipping straight
into a canary with a shadow-testing phase that never actually looked at
the traffic that mattered.

**2. What the shadow test should explicitly check.** Beyond an aggregate
output-difference comparison, the shadow test should compute and report
its eval-score comparison **broken out by every traffic subcategory known
at the time** — language, query type, whatever segmentation the product
already tracks for other purposes. Requiring a minimum per-segment sample
before shadow testing is considered "done" is realistic for *known*
subcategories (the ones a team already has a name for); it obviously
cannot guarantee coverage for a subcategory nobody has thought to segment
on yet — which is exactly why shadow testing being clean is still not
sufficient justification to skip a graduated canary afterward, per this
session's own lesson.

## Part 2 — Canary steps and thresholds

**3. Traffic steps.** 5% -> 25% -> 100% (matching this session's running
example) is a reasonable default — early steps stay small enough to bound
blast radius tightly while the model is least proven, and the jump from
25% to 100% is the point where infrastructure load and cost the earlier
steps couldn't fully exercise finally get tested too. Later, larger-percentage
steps should require a **larger** minimum sample size before promoting,
not the same fixed number throughout — a 25% step naturally accumulates
requests faster than a 5% step in the same wall-clock time, so scaling the
required sample with the step's expected traffic keeps the "how long do we
realistically wait here" answer roughly consistent across steps, rather
than making the smallest step the awkward bottleneck of the whole ramp.

**4. Scenario A — indefinite HOLD.** Waiting indefinitely isn't
acceptable — a canary that never gets enough data to decide either way
isn't cautious, it's stuck, and "stuck" quietly becomes "the old model
stays in charge forever" without anyone deciding that on purpose. The
right answer is a **time-boxed escalation**: if a step hasn't reached its
minimum sample size within a defined window (say, 3 days for a 10% step),
that's itself a signal requiring a human decision — increase the traffic
percentage specifically to gather data faster (a deliberate choice, not an
automatic bypass of the sample-size check), or accept a longer timeline
and say so explicitly, logged the same way an override for Scenario B's
kind of segmented risk would be. What's not acceptable is silence — the
absence of a decision is not the same thing as a safe default.

## Part 3 — Rollback triggers

**5. An additional signal for a support product specifically: escalation
rate to a human agent.** For a customer-support LLM, a rising rate of
conversations that end in "connect me to a human" is a strong, specific
signal that the automated eval score and thumbs-down rate might not fully
capture — a user can rate an individual response fine while still not
trusting the overall conversation enough to stay with the bot. It's worth
tracking as its own trigger, not folded into the eval score, because it
measures something structurally different: session-level trust, not
per-response quality — the same reason Session 8.5's lesson tracks
negative feedback and eval score as two separate signals rather than
collapsing them into one number.

**6. Scenario B — segmented metrics required before promotion.** Yes: any
canary step should require the eval-score-vs-floor and
negative-feedback-vs-baseline checks to pass **per known subcategory with
an adequate sample**, not just in aggregate — using the same
`min_sample_size` logic already built for the aggregate case, just applied
per segment. For a subcategory too rare to reach a trustworthy sample size
within a normal step's duration (a rare language, say), the policy should
not silently accept the blind spot — it should extend that specific
step's duration (or, if urgency requires it, escalate traffic
specifically to gather that segment's data faster, exactly as in the
Scenario A escalation) rather than letting the step promote on an
aggregate number that a known-thin segment might be hiding a regression
inside of.

## Part 4 — General rules that generalize

**7. The rule generalizes by being written about "known traffic
subcategories" as a category, not about language specifically.** Whatever
subcategories a team already tracks for other purposes (support topic,
account tier, device type, language) should feed the same segmented
sample-size and threshold logic — the policy shouldn't hardcode "check
English vs. non-English," it should say "check every subcategory the
product already segments on, with the same sample-size-before-acting rule
applied per segment." That's what makes it survive contact with a future
model version whose relevant subcategories look nothing like this one's.

**8. Both a code problem and a policy problem, and the policy has to come
first.** `ramp_decider.py` genuinely cannot check a rollback trigger on
data it never receives — that's a real code gap: the metrics pipeline
feeding it needs to compute and attach per-segment eval scores and
feedback rates, not just one blended number per step, before any segmented
check can run at all. But writing that code without first deciding *which*
segments matter, what sample size counts as trustworthy per segment, and
what happens when a segment can't reach that sample size in a normal
step's duration would just be guessing at requirements nobody agreed on —
exactly the trap Session 8.1's project also named: the checker only does
what it's told to check, and someone has to decide what that should be
before the code can express it.
