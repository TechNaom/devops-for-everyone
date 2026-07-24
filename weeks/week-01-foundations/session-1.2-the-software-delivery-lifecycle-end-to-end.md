# Session 1.2: The Software Delivery Lifecycle, End to End

**Week:** 1 — Foundations & DevOps Culture
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 1.1 made the case that DevOps is a set of practices and a culture, not a job title stapled onto whoever used to be called "the ops guy." That's fine to believe in the abstract, but it doesn't mean much until you can point at the mechanics of shipping software and say precisely where that culture shows up. That's what this chapter does.

Every piece of software that reaches a user travels through the same handful of stages: someone commits a change, something builds it, something tests it, something deploys it, and then it runs, in production, in front of real people, generating real signals about whether it worked. Teams that treat this as a straight line — write code, throw it over a wall, move to the next ticket — get surprised by outages and slow releases, with nobody really owning what happens after the code leaves their laptop. Teams that treat it as a loop, with practice embedded at every stage instead of tacked on at the end, ship faster and get paged less. This chapter walks the loop stage by stage, then traces one real change through it so the abstraction has a face.

---

## Part 1: The Lifecycle as a Loop

### The stages, named precisely

Strip away the tooling-specific jargon and every software delivery pipeline reduces to seven moments:

1. **Commit.** A developer pushes a change to source control — a new feature, a bug fix, a config tweak. This is the trigger for everything downstream.
2. **Build.** Continuous integration (CI) compiles or bundles the code, resolves dependencies, and produces something runnable.
3. **Test.** Automated checks run against the build — unit tests first, then broader tests that exercise how pieces work together. Week 3 goes deep on how these stages are actually structured; for now, the point is just that testing isn't one step, it's a graduated series of increasingly expensive, increasingly realistic checks.
4. **Package.** The tested build gets turned into a deployable artifact — a container image, a binary, a signed package — something with a version number that can be handed to a deployment system without ambiguity about what's inside it.
5. **Deploy.** The artifact gets placed into an environment — staging, then production — using some repeatable, ideally automated process.
6. **Operate.** The software runs. Real traffic hits it. It gets monitored, logged, and observed for how it's actually behaving under real conditions.
7. **Feedback.** Signals from operating the software — an incident, a slow endpoint, a support ticket, a usage pattern nobody expected — get routed back to the people deciding what to build next.

### Why "loop" and not "line"

That seventh stage is the one line-thinkers skip, and it's the one that matters most. A pipeline diagram with an arrow from "deploy" pointing off the edge of the page implies the story ends at deployment. It doesn't — the entire reason to instrument production and read incident reports is that stage six generates information stage one needs. A spike in checkout errors after a release is a commit waiting to happen: a rollback, a hotfix, or at minimum a backlog item that changes what the team builds next. A slow database query discovered under real load becomes a refactor. A dependency-scanner alert becomes next week's version-bump commit.

Draw the seven stages as a circle, not a road: commit feeds build, build feeds test, test feeds package, package feeds deploy, deploy feeds operate, and operate feeds back into commit. The loop only has value if it actually closes. A team that ships to production but never looks at what happens afterward has automated the forward path and left the feedback path manual, slow, or nonexistent — exactly the gap DevOps practice exists to close.

---

## Part 2: Where DevOps Practice Intervenes

Here's the idea worth sitting with: DevOps isn't a stage. It isn't "the deploy step" or "the team that manages the servers." It's a set of practices layered onto *every* stage of the loop above, changing what happens at each one. The clearest way to see this is to compare the same stage with and without DevOps practice applied.

### Testing: shifted left vs. bolted on at the end

**Without DevOps practice:** testing is a separate phase, owned by a separate team, that starts after development is "done." A developer finishes a feature, throws it over the wall, and a QA team spends days manually testing it before release is cleared. Bugs found this late are expensive — the author has moved on, context is cold, and a fix has to be re-reviewed and re-tested from scratch.

**With DevOps practice:** testing shifts left — automated tests run the moment code is committed, as part of the same pipeline that builds it, and developers write and maintain tests for their own code instead of handing that off. A broken test fails the build in minutes, while the change is still fresh in the author's head. This doesn't eliminate manual or exploratory testing; it moves the cheap, repeatable checks as early as they can go, so human attention gets spent on what automation genuinely can't catch.

### Infrastructure: a ticket to another team vs. code alongside the app

**Without DevOps practice:** a developer needs a new environment variable, a new queue, or a bigger database, and files a ticket to an infrastructure team. It sits in a queue for days, gets picked up by someone with no context on why it's needed, and the loop stalls on a handoff.

**With DevOps practice:** infrastructure is defined as code, versioned alongside the application it supports, and reviewed the same way application code is reviewed. The developer who needs the new queue writes the Terraform or Kubernetes manifest change themselves, and it goes through the same commit-build-test-deploy loop as everything else. Week 7 covers Infrastructure as Code in depth; the point here is narrower — infrastructure changes stop being a separate, slower process running alongside the lifecycle, and become one more kind of change moving through the same loop.

### Production: "ops problem" vs. shared, observable, owned collaboratively

**Without DevOps practice:** once code deploys, it becomes someone else's problem. Developers write features; a separate operations team fields pages and tries to reconstruct what a system is doing from the outside. When something breaks, there's a structural incentive to find whose "side" the bug belongs to before fixing it.

**With DevOps practice:** the people who build a feature help define what "healthy" looks like for it, instrument it with metrics and logs that make sense to whoever's debugging it at 2 a.m., and — on teams practicing this fully — carry a pager for the systems they build. Production observability becomes a joint responsibility rather than a wall between "developers" and "operators." Week 10 goes deep on the mechanics (metrics, logs, traces, SLOs); here, the point is that this is a *practice* choice, not an unavoidable feature of how software works.

None of this means every team must do all of this maximally on day one. DevOps practice is a set of decisions made repeatedly, at each stage, about how much automation, ownership, and feedback to build into the loop — not a department, and not a stage you can point at on the diagram.

---

## Part 3: A Change, Traced End to End

Abstractions are easier to hold onto with a concrete story attached. Here's one: a checkout page has a bug where a discount code with a trailing space (a user pastes `SAVE10 ` instead of `SAVE10`) silently fails to apply, and a support ticket volume spike traces back to it.

**Commit.** An engineer reproduces the bug locally, writes a one-line fix — trimming whitespace before validating the discount code — and adds a unit test asserting `SAVE10 ` and `SAVE10` behave identically. She commits fix and test together, referencing the support ticket, and opens a pull request. Responsibility: the engineer, plus a reviewer who reads the diff before it merges.

**Build.** The moment the pull request opens, a CI pipeline kicks off automatically — pulls the branch, installs dependencies, compiles the application. Responsibility: the CI system, triggered by a webhook; no human remembers to "kick off the build."

**Test.** The pipeline runs the unit suite, including her new test, in seconds, then a broader integration suite exercising the checkout flow against a test database and a stubbed payment provider — confirming the fix doesn't break adjacent behavior (a code with a legitimate trailing space typed by a screen reader, say). Week 3 covers how these test tiers get structured; here, what matters is that this happens automatically, before a human even opens the diff.

**Package.** Once tests pass and the pull request merges to trunk, the pipeline builds a versioned container image — tagged with a commit hash — and pushes it to an internal registry. Responsibility: the CI/CD system; nobody hand-copies files onto a server.

**Deploy.** An automated pipeline pulls the new image and rolls it out — staging first, where a smoke test confirms checkout works end to end, then production via a gradual rollout (a slice of traffic first, watched for errors, then the rest). Week 8 covers deployment strategies in depth; here, the relevant fact is that a one-line fix reaches production without anyone manually running a deploy script from their laptop.

**Operate.** The fix is live. Dashboards the team already had — checkout success rate, discount-code redemption rate, checkout error rate — show recovery within the hour. An on-call engineer would have been paged automatically had the deploy made anything worse; nobody was.

**Feedback.** Support ticket volume for "discount code doesn't work" drops to baseline the next day. In a short retro, the team notes that trailing-whitespace validation is worth checking on other input fields — a backlog item, and the next commit the loop produces.

Every stage here had both a human and a system involved, and the work never stalled waiting for a ticket to be picked up by an unrelated team. That's DevOps practice at every stage, working.

---

## Part 4: Measuring the Loop: DORA Metrics

"We ship pretty fast" and "our pipeline works well" are opinions. The DevOps Research and Assessment (DORA) program — originally an independent research effort, now part of Google Cloud — spent years studying what actually separates high-performing software teams from the rest, and converged on four measurable indicators, now the industry-standard way teams benchmark their delivery loop:

- **Deployment frequency** — how often an organization successfully releases to production. Elite performers deploy on demand, multiple times a day; low performers might deploy once every few months.
- **Lead time for changes** — the time from a commit landing to that change running successfully in production. This is the "how fast can we safely ship a one-line change" question made literal and measurable, and it's a direct read on how much of the loop above is automated versus manual and ticket-gated.
- **Change failure rate** — the percentage of deployments that cause a failure in production (an incident, a rollback, a hotfix) requiring remediation.
- **Time to restore service** — how long it takes to recover once a production failure happens.

Notice what these four measure together: the first two describe *speed* (how fast can we ship), the last two describe *stability* (how safely, and how quickly we recover if we're wrong). DORA's research finding — replicated across years of the *State of DevOps Report* — is that these aren't in tension the way intuition suggests. The highest-performing teams are fast *and* stable at once, because the practices that make deployment safe (small changes, strong automated testing, fast rollback) are the same ones that make it fast.

For the checkout bug traced above: lead time is the clock from commit to the fix reaching 100% of production traffic — on a well-built pipeline, minutes to hours, not days. Deployment frequency is a property of the *team*, not this one change: how often this pipeline runs, across all changes, in a given week. Had this deploy triggered a rollback, it would count against that week's change failure rate; the time from noticing the problem to rolling back cleanly would be that incident's time to restore service.

You don't need elaborate tooling to start tracking these. A shared log of every deployment with a timestamp, and every incident with a start and resolution timestamp, is enough to compute all four by hand — exactly what this session's exercise has you do.

---

## A Forward Pointer: When What's Shipping Is a Model, Not Just Code

Everything above assumes the artifact moving through the loop is application code — deterministic, testable with an assert statement, behaving the same way today as next Tuesday. Session 1.4 covers, in real depth, what changes when the artifact is a trained model or a prompt template instead: training data has its own version history alongside the code, "testing" means evaluating against a dataset rather than asserting exact outputs, and the same model can behave differently on inputs it's never seen. The seven-stage loop still exists — a model still gets built, tested, packaged, deployed, and observed — but several stages need different tools and judgment calls. Worth knowing the difference exists now; the full treatment is two sessions away.

---

## Points to Remember

- **The lifecycle is a loop, not a line**: commit → build → test → package → deploy → operate → feedback, and the feedback stage is what makes it a loop — signals from production route back into what gets built next.
- **DevOps practice isn't a stage — it's embedded at every stage**: shift-left testing at the test stage, infrastructure-as-code at the build/deploy boundary, and shared production ownership at the operate stage are three concrete examples of the same underlying shift.
- **A single traced change touches every stage**, with both a human and an automated system responsible at each one — and a well-built pipeline moves a one-line fix through all seven stages without a manual handoff stalling it.
- **Lead time for changes and deployment frequency are real, measurable engineering metrics**, not vibes — and DORA's four metrics (deployment frequency, lead time for changes, change failure rate, time to restore service) are the industry-standard way teams benchmark this.
- **Speed and stability aren't in tension** — DORA's research finding is that the practices making deployment safe are the same ones that make it fast.
- **Shipping a model or a prompt changes several of these stages** in ways Session 1.4 covers in depth — the loop's shape holds, but "testing" and "deploying" mean something different when the artifact isn't deterministic code.

---

## Quick Check: Fill in the Blanks

1. The seven stages of the software delivery lifecycle are commit, build, test, package, deploy, operate, and __________.
2. The lifecycle is best understood as a __________, not a line, because signals from production route back into what gets built next.
3. Moving automated tests earlier in the pipeline, so they run at commit time instead of after a separate QA phase, is called shifting __________.
4. The four DORA metrics are deployment frequency, __________ for changes, change failure rate, and time to restore service.
5. DORA's research finding is that speed and __________ are not actually in tension — the practices that make deployment safe are the same ones that make it fast.

**Answers:** 1. feedback — 2. loop — 3. left — 4. lead time — 5. stability

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-01/session-1.2-quiz.md`](../../assessments/quizzes/week-01/session-1.2-quiz.md) · Answer key: [`assessments/answer-keys/week-01/session-1.2-quiz-answers.md`](../../assessments/answer-keys/week-01/session-1.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through the software delivery lifecycle, end to end. Where specifically does 'DevOps' show up in that walkthrough, rather than being a separate stage?"*
2. *"What's the difference between deployment frequency and lead time for changes, and why do teams track both instead of just one?"*
3. *"A team ships fast but has a high change failure rate. What does that suggest about their pipeline, and what would you look at first?"*
4. *"Why is 'feedback' considered part of the delivery lifecycle instead of a separate, later activity?"*
5. *"What changes about this lifecycle when what's being shipped is a model instead of application code?"*

---

## Core path — guided activity

**Trace a Change and Compute the Metrics.** You'll map a real or realistic code change through all seven lifecycle stages using a worksheet template, then run a small Python script that computes deployment frequency and lead time for changes from a sample list of deployment timestamps. Full instructions: [`codebase/exercises/week-01/session-1.2/`](../../codebase/exercises/week-01/session-1.2/).

## Pro path — extended challenge

You'll work with a messier, more realistic dataset that includes rollbacks and failed deployments, compute all four DORA metrics (not just the two from the Core path), and write a short analysis of what those numbers suggest about the team's delivery practice — where the pipeline is strong, and where it's likely to be a bottleneck.

## What's next

Session 1.3 — **Version Control at Scale** — takes the "commit" stage from this chapter and goes deep on it: trunk-based development vs. GitFlow, and the monorepo vs. polyrepo trade-offs a growing team eventually has to make.
