# Session 8.1: CD vs. CI

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Week 3 built the case for Continuous Integration and had you design and harden a build pipeline. Everything since then — containers, Kubernetes, Infrastructure as Code — has assumed that once a change is built, tested, and packaged, *something* gets it running in front of users. That "something" is Continuous Delivery, and most teams say "CI/CD" as one word so often that the boundary between the two blurs into a single undifferentiated pipeline — which is exactly how a Friday-afternoon deploy nobody actually reviewed ends up in production. This chapter draws the line precisely, because Week 8's remaining sessions — deployment strategies, GitOps, ArgoCD/Flux, progressive delivery for models — are all answers to problems that only make sense once CI's job and CD's job are separated in your head.

---

## Part 1: Where CI's Job Actually Ends

### CI answers one question

Week 3 defined Continuous Integration as the practice of merging code changes frequently and validating each one automatically — compiling it, running its tests, maybe a security scan or a lint pass. CI answers exactly one question: **is this specific change, combined with everything else on the branch, good?** Its output is a verdict (pass or fail) and, when it passes, a versioned, reviewable **artifact** — a built binary, a container image, a wheel file — that represents "this is what the code looked like at commit `abc123`, and it passed every check we ran against it."

That's where CI's job ends. CI does not know, and structurally cannot know, whether that artifact should run in production right now, this afternoon, for every user. It has no concept of a deployment environment, a rollout strategy, or a rollback plan — those aren't things CI was ever built to reason about. A green CI pipeline is a claim about the *quality of the code*, not a claim about the *safety of releasing it*.

<div class="what-is">
<span class="label">What is... an artifact, precisely?</span>
An artifact is the durable, versioned *output* of a successful CI run — a container image tagged with a commit SHA, a compiled binary, a Python wheel, a serialized model file — stored somewhere addressable (a registry, an artifact store) so that anything downstream can reference it by an exact, immutable identifier instead of "whatever's on the main branch right now." CI's entire value collapses without this: if "passed CI" doesn't produce something concrete and immutable to point at, nobody downstream can be certain the thing they're about to deploy is actually the thing that was tested.
</div>

### CD answers a different question

**Continuous Delivery** picks up exactly where CI leaves off and answers a different question: **is this specific artifact running where it needs to be running, safely?** That covers everything CI structurally doesn't: choosing a deployment strategy (Session 8.2), deciding which environment gets the artifact first, deciding who — or what — approves the release, watching the rollout for signs of trouble, and rolling back cleanly if something goes wrong. CD is not "the last stage of the CI pipeline." It's a genuinely separate practice with its own concerns, its own failure modes, and — as GitOps (Session 8.3) will argue — often its own separate tooling entirely.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>CI answers "is this change good?" and its output is a verdict plus a versioned, immutable artifact.</li>
<li>An artifact matters because it's the concrete, addressable thing everything downstream can point at by exact identifier — without it, "passed CI" doesn't reliably mean anything by the time it's deployed.</li>
<li>CD answers a different question — "is this artifact running where it needs to be, safely?" — covering deployment strategy, approval, rollout monitoring, and rollback, none of which CI was ever built to reason about.</li>
</ul>
</div>

---

## Part 2: Continuous Delivery vs. Continuous Deployment

"CD" itself hides a second, sharper distinction that matters even more than the CI/CD line once you're actually running a pipeline.

**Continuous Delivery** means every change that passes CI is *automatically prepared to be released* — packaged, staged, verified against a staging environment — but a human makes the explicit decision about *when* it actually goes to production. The pipeline does everything up to and including "this is ready to ship, waiting on approval." Release is a deliberate, reviewable action.

**Continuous Deployment** goes one step further: every change that passes CI (and whatever automated gates the pipeline defines) is released to production automatically, with no human approval step at all. There's no "waiting for someone to click deploy" — passing the pipeline *is* the deploy decision.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">delivery-vs-deployment.txt</span>
</div>
<pre><code>CONTINUOUS DELIVERY:
  commit -> CI (build, test) -> package artifact -> stage -> [HUMAN APPROVES] -> production
                                                          ^
                                            the pipeline stops here and waits

CONTINUOUS DEPLOYMENT:
  commit -> CI (build, test) -> package artifact -> stage -> production
                                                          (no human gate -- passing IS the release decision)</code></pre>
</div>

Neither is "more mature" than the other in the abstract — they trade off differently. Continuous Deployment gives you the fastest possible feedback loop and removes the bottleneck of a human being available to click approve, but it requires enough automated test and gate coverage that "passed the pipeline" is genuinely trustworthy as a release decision on its own — a team that isn't there yet and deploys continuously anyway is just moving the same risk from "reviewed by a human" to "reviewed by nobody, faster." Continuous Delivery keeps a human in the loop for the final call, which costs you deploy latency and requires someone to actually be available and paying attention, but it's the safer default for anything where a bad release is expensive, hard to detect quickly, or hard to reverse.

<div class="real-world">
<span class="label">Which one is a model rollout?</span>
Almost nobody runs true Continuous Deployment for a new model version — Session 8.5 covers exactly why. A new model can regress in ways CI-style automated tests don't reliably catch (subtler output-quality drops, new failure modes on inputs the eval set didn't cover), so most serious ML platforms use Continuous Delivery with an extra kind of gate CI can't provide at all: an **evaluation gate**, where the new model's outputs are scored against a benchmark, and a human or an automated quality threshold — not just "the code compiled and unit tests passed" — decides whether it's safe to promote. The pipeline still builds and packages automatically; the release decision still needs a check CI was never designed to perform.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Continuous Delivery: every passing change is automatically packaged and staged, ready to release — a human makes the explicit call on when.</li>
<li>Continuous Deployment: every passing change releases to production automatically, no human approval step at all.</li>
<li>Neither is unconditionally better — Deployment trades safety for speed and requires trustworthy automated gates; Delivery keeps a human in the loop at the cost of deploy latency. Model rollouts almost always need Delivery plus an evaluation gate CI structurally can't provide.</li>
</ul>
</div>

---

## Part 3: Why Teams Blur the Line (and What It Costs Them)

Saying "CI/CD pipeline" as one phrase so often that it stops feeling like two things is how the line actually gets lost in practice, not in theory. The most common real version of this: a single YAML file where the last few steps after "run tests" are `docker push` followed immediately by `kubectl apply` against production, with no gate, no separate approval, and no distinction in the pipeline's structure between "we validated this" and "we released this." When someone asks "who reviewed this deploy," the honest answer is often "nobody — it happened because the tests passed," which is a CI verdict being used to make a CD decision it was never designed to make.

This isn't a purely theoretical risk. Bundling CI and CD into one undifferentiated pipeline costs a team three concrete things:

- **No independent rollback.** If the build step and the deploy step are the same pipeline run, rolling back a bad release often means re-running the entire pipeline from scratch — rebuilding, re-testing — rather than simply re-pointing the deployment at the last-known-good artifact, which is what a properly separated CD process (and GitOps, specifically) makes trivial.
- **No place to insert a gate that isn't a test.** An evaluation score, a manual sign-off from a specific approver, a deployment-window restriction ("no Friday-afternoon prod deploys") — none of these are things CI's pass/fail test-runner concept was built to express. A blurred pipeline either skips these gates entirely or bolts them on as a fragile extra step nobody fully trusts.
- **No clear place to answer "what's actually running in production right now."** When build and deploy are the same undifferentiated process, "what's live" is answered by "whichever pipeline run happened to be the most recent one that didn't fail" — which is a much weaker, more accidental answer than a CD process that explicitly, intentionally declares what's supposed to be running (a theme Session 8.3's GitOps directly builds on).

<div class="real-world">
<span class="label">The Friday Deploy Nobody Reviewed</span>
A team's single pipeline file runs unit tests, then immediately runs <code>kubectl apply</code> against production the moment tests pass — no staging step, no approval gate, no distinction anywhere in the file between "validated" and "released." A dependency-bump commit merges at 4:50 PM on a Friday, sails through CI (the tests that exist are all unit tests; nothing exercises the database migration the bump quietly triggers), and is live in production by 4:52. The on-call engineer discovers the outage at 6 PM, and the honest answer to "who approved this deploy" is nobody — a green checkmark on a test suite made the release decision by default, because the pipeline never distinguished "this passed CI" from "this should go to production this instant." Nothing here required malice or incompetence — it's exactly what an undifferentiated CI/CD pipeline does by construction, every single time it runs.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Saying "CI/CD" as one undifferentiated pipeline is how the boundary gets lost — often literally a `docker push` immediately followed by a production deploy, no gate in between.</li>
<li>Blurring the line costs a team independent rollback, a place to insert non-test gates (evaluation scores, manual approval, deploy windows), and a clear, intentional answer to "what's actually running right now."</li>
<li>A green CI pipeline making a release decision by default — because nothing in the pipeline ever distinguished "validated" from "released" — is how a change nobody reviewed ends up live in production.</li>
</ul>
</div>

---

## Part 4: Why This Distinction Matters More for AI/ML Delivery

Everything above applies to any software delivery pipeline, but three things about shipping models and AI-serving infrastructure specifically raise the cost of treating CI's verdict as a release decision:

- **"Tests passed" and "this model is safe to serve" are much further apart than for typical application code.** A unit-test suite can verify a model-serving container starts up and returns a response in the right shape; it generally cannot tell you the new model's *answers got worse* on the kinds of inputs real users actually send. That gap is exactly why model delivery needs its own gate — an evaluation pipeline (previewed here, built properly in Session 12.4) — that CI's pass/fail concept was never designed to express.
- **Rollback is heavier.** Rolling back a typical stateless web service means re-pointing traffic at the previous container image — fast, cheap, low-risk. Rolling back a model deployment can mean re-loading multi-gigabyte weights onto GPU nodes, re-warming caches, and re-establishing whatever serving infrastructure the new version required — which means the *decision* to release in the first place needs to be more deliberate, not less, precisely because undoing it is expensive.
- **The blast radius of an unreviewed release is often invisible until much later.** A broken web page fails loudly and immediately. A model that got quietly worse at a specific category of query can serve wrong answers for days before anyone notices a pattern — which is exactly why "CI passed, so we shipped it" is a materially riskier default for a model release than for most application code.

<details>
<summary>Go Deeper: does this mean AI teams should never use Continuous Deployment?</summary>
<p>
Not automatically — it depends on what's actually being deployed. A model-serving *application layer* (the API wrapper, the request-routing logic, the caching layer around a model that itself isn't changing) can reasonably run true Continuous Deployment, the same as any other well-tested service, because ordinary CI tests genuinely do cover its correctness. It's specifically the *model artifact itself* — new weights, a fine-tuned checkpoint, a changed prompt-and-model combination that materially changes output behavior — where an evaluation gate belongs before automatic release, because that's the part ordinary tests structurally can't validate. The practical rule: draw the CD boundary around whatever CI genuinely can verify, and require a distinct promotion gate for whatever it can't.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"Tests passed" and "this model is safe to serve" are further apart than for typical code — model quality regressions need an evaluation gate CI's pass/fail concept can't express.</li>
<li>Rolling back a model deployment is heavier than rolling back a stateless service (weights, GPU warm-up, serving infra) — which argues for a more deliberate release decision, not a faster automatic one.</li>
<li>A model that quietly got worse can go unnoticed far longer than a broken web page — raising the cost of treating a green CI pipeline as a release decision.</li>
</ul>
</div>

---

## Points to Remember

- **CI answers "is this change good?" and produces a versioned, immutable artifact** — a claim about code quality, not about release safety.
- **CD answers "is this artifact running where it needs to be, safely?"** — deployment strategy, approval, rollout monitoring, and rollback, none of which CI was built to reason about.
- **Continuous Delivery keeps a human decision before production release; Continuous Deployment removes that gate entirely** — neither is unconditionally better; it's a real trade between deploy speed and how much you trust your automated gates.
- **Bundling CI and CD into one undifferentiated pipeline costs a team independent rollback, a place to insert non-test gates, and a clear intentional answer to "what's running right now."**
- **A green CI pipeline making a release decision by default — with no explicit gate between "validated" and "released" — is how unreviewed changes end up in production**, without anyone deciding that should happen.
- **Model delivery needs its own gate CI structurally cannot provide: an evaluation check**, because "tests passed" and "this model didn't get worse" are much further apart than for typical application code.
- **Rollback for a model deployment is heavier than for a stateless service**, which argues for a more deliberate release decision precisely because undoing it costs more.

---

## Quick Check: Fill in the Blanks

1. CI produces a versioned, immutable __________ — a container image, binary, or wheel addressable by an exact identifier.
2. CD answers whether that artifact is running where it needs to be, __________ — a question CI structurally cannot answer.
3. Continuous __________ automatically prepares every passing change for release but leaves the final production release decision to a human.
4. Continuous __________ releases every passing change to production automatically, with no human approval gate at all.
5. A pipeline that runs tests and immediately deploys to production with no gate in between lets a green __________ result make the release decision by default.
6. Model delivery typically needs an __________ gate — a check CI's pass/fail concept was never designed to express.

**Answers:** 1. artifact — 2. safely — 3. Delivery — 4. Deployment — 5. CI — 6. evaluation

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.1-quiz.md`](../../assessments/quizzes/week-08/session-8.1-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.1-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"Where exactly does CI's job end and CD's job begin? What can CD tell you that CI structurally cannot?"*
2. *"Explain the difference between Continuous Delivery and Continuous Deployment, and describe a situation where each is the right default."*
3. *"What does it cost a team, concretely, to run CI and CD as one undifferentiated pipeline instead of two distinct stages?"*
4. *"Why is 'CI passed, so we deployed it automatically' a riskier default for a model release than for a typical web service release?"*
5. *"A teammate says 'we already do Continuous Deployment, our pipeline auto-deploys on every green build.' What follow-up question would you ask to find out if that's actually safe?"*

---

## Core path — guided activity

**Build a release-readiness gate checker.** You'll write a small Python script that takes a CI pipeline's results (`pipeline_result.json` — tests passed, coverage percentage, security-scan status, artifact version) and a per-environment release policy (`release_policy.json` — minimum coverage, whether manual approval is required, allowed deploy windows) and decides, for a given target environment, whether the release is `ALLOW`, `BLOCK`, or `NEEDS_APPROVAL` — with a clear reason for the decision. Full instructions: [`codebase/exercises/week-08/session-8.1/`](../../codebase/exercises/week-08/session-8.1/).

## Pro path — extended challenge

You'll design a **promotion-gate policy across dev, staging, and production for a model-serving pipeline** — deciding which gates apply at each tier, when human approval is mandatory versus automatic, and specifically how the policy has to change once the artifact being promoted is a new model version rather than an ordinary application build. Full instructions: [`chapters/session-8-1-cd-vs-ci/project/index.html`](../../chapters/session-8-1-cd-vs-ci/project/index.html).

## What's next

Session 8.2 — **Deployment Strategies** — takes CD's release decision and asks the next question: once you've decided to release, *how* does traffic actually move from the old version to the new one — blue-green, canary, and rolling, with real trade-offs between blast radius, cost, and rollback speed.
