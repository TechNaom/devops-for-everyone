# Worksheet: Trace a Change Through the Lifecycle (Worked Example)

**The change I'm tracing:** Fixed a bug where discount codes with trailing
whitespace (e.g. a user paste of `SAVE10 ` instead of `SAVE10`) silently
failed to apply at checkout, discovered via a spike in support tickets.

---

## Stage-by-stage trace

### 1. Commit
- **What happened:** Engineer reproduced the bug locally, wrote a one-line
  fix (trim whitespace before validating the code) plus a new unit test
  asserting `SAVE10 ` and `SAVE10` behave identically. Committed both
  together with a message referencing the support ticket, opened a pull
  request.
- **Responsible:** The engineer, plus a reviewer who reads the diff before
  merge.

### 2. Build
- **What happened:** CI pipeline triggered automatically on pull-request
  open. Pulled the branch, installed dependencies, compiled the app.
- **Responsible:** The CI system, triggered by a webhook — no manual step.

### 3. Test
- **What happened:** Full unit suite ran (including the new test) in
  seconds, followed by an integration suite exercising the checkout flow
  against a test database and stubbed payment provider, confirming the fix
  didn't break a legitimate trailing-space case (e.g. screen-reader input).
- **Responsible:** The CI pipeline; results posted directly on the PR.

### 4. Package
- **What happened:** On merge to trunk, the pipeline built a versioned
  container image tagged with the commit hash and pushed it to the internal
  registry.
- **Responsible:** The CI/CD system — no hand-built artifacts.

### 5. Deploy
- **What happened:** Automated deployment pipeline rolled the new image
  out to staging first (smoke test confirmed checkout worked end to end),
  then to production via a gradual rollout — a small percentage of traffic
  first, watched for errors, then the rest.
- **Responsible:** The deployment pipeline; an engineer watching the
  rollout dashboard during the ramp.

### 6. Operate
- **What happened:** Fix went live. Checkout success rate and discount-code
  redemption rate, already on an existing dashboard, recovered within the
  hour. No on-call page fired, since nothing got worse.
- **Responsible:** The observability stack (dashboards, alerting); the
  on-call engineer as a backstop.

### 7. Feedback
- **What signal came back:** Support ticket volume for "discount code
  doesn't work" dropped to baseline within a day, confirmed by the support
  team.
- **What it changed:** A short retro flagged trailing-whitespace validation
  as a pattern worth checking on other input fields — logged as a new
  backlog item, becoming the next commit this loop produces.

---

## Which DORA metrics apply?

| Metric | Applicable? | Data point from this change |
|---|---|---|
| Deployment frequency | Yes, as one data point among many | This is one of however many deployments this pipeline ran this week — it contributes to, but doesn't alone define, the week's frequency. |
| Lead time for changes | Yes, directly | Time from the 10:00 AM commit to the fix reaching 100% of production traffic — roughly 25 minutes to a few hours in a well-built pipeline. |
| Change failure rate | Yes, as a "no" data point | This deployment did *not* cause an incident or require a rollback, so it counts as a success in this metric's denominator. |
| Time to restore service | Not applicable here | No incident occurred as a result of *this* deploy, so there's no restoration time to measure for it. It would apply to the original bug's discovery-to-fix window if you were measuring how long the discount-code bug itself went unresolved, but that's a different question than this deploy's own metrics. |

---

## Reflection

- **Fastest stage:** Build and Test — both fully automated, both completed
  in well under a minute combined.
- **Slowest potential stage:** Deploy, only because the gradual rollout is
  deliberately paced to watch for errors before reaching all users — that's
  a safety trade-off, not a bottleneck.
- **Without DevOps practice:** the Test stage would look completely
  different — instead of an automated suite completing in seconds, a
  separate QA team would need to be looped in, likely adding days before
  the fix ever reaches a review stage, let alone production. The whole
  lead time for this one-line fix could easily stretch from "under a day"
  to "over a week."
