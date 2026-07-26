# Session 3.3: Testing Automation in CI

**Week:** 3 — Continuous Integration
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 3.1 introduced the testing pyramid as a shape: lots of fast unit tests at the bottom, fewer integration tests in the middle, a thin layer of end-to-end tests at the top. That's the right mental model, but a shape doesn't tell you how to actually run any of this in a CI pipeline, what happens when your system is made of a dozen independently deployed services instead of one binary, or what to do the first time a test fails, you re-run it, and it passes — and everyone in the room quietly decides that's normal.

This chapter goes deep on those three practical questions. First, what unit and integration tests actually require differently from CI infrastructure — not in theory, but in terms of what has to be provisioned, how long each stage takes, and how failures should be triaged. Second, contract testing — a specific, underused technique for verifying that services still honor the promises other services depend on, without needing a full end-to-end environment to check it. Third, and most important: the flaky test problem, honestly. Flaky tests are not a minor annoyance to be tolerated with a shrug and a re-run button. They are a slow-acting poison that teaches an engineering organization to stop trusting its own CI pipeline — which is exactly the condition under which a real, serious failure slips through unnoticed. By the end of this chapter you'll have taken apart a genuinely flaky test suite, fixed it for real, and thought through how this problem is managed not just in one repo, but across hundreds of pipelines at organization scale.

---

## Part 1: Unit and Integration Tests in CI Practice

### The pyramid, restated as an infrastructure problem

Session 3.1 covered *why* the pyramid is shaped the way it is — unit tests are cheap and numerous because they're fast and isolated; integration tests are fewer because they're slower and require more setup; end-to-end tests are fewest because they're slowest and most brittle. This session picks up exactly where that leaves off: what does "requires more setup" actually mean for a CI pipeline that has to run all of this on every single pull request, dozens of times a day?

**Unit tests**, in CI practice, share one defining property: they need nothing outside the process running them. No database, no network call, no filesystem dependency beyond maybe a temp directory, no other service. A unit test for a function that calculates a shipping cost from a weight and a zone table doesn't need a real database — it needs the function and some inputs. That property is what makes unit tests cheap to run in bulk: a CI runner can execute thousands of them in parallel across multiple workers, in a container with no provisioned dependencies at all, finishing in seconds. This is also why unit tests belong at the base of every pull request's required checks — they're the fastest possible signal, so they should run first and block everything else if they fail.

**Integration tests** break that property on purpose — that's the point of them. An integration test for "does this repository class correctly save an order and enforce the unique-order-id constraint" needs an actual database, because the behavior under test *is* the interaction with that specific piece of infrastructure — connection handling, constraint enforcement, transaction behavior, query correctness against a real schema. Mocking the database in that test would mean testing your mock's behavior, not the database's, which defeats the purpose.

<div class="code-window-note">

```
CI runner responsibilities, by test tier:

Unit tests:
  - spin up N parallel workers, no external services
  - runtime target: whole suite in well under a minute
  - failure = something in the code is actually broken; treat as high-signal

Integration tests:
  - provision a real (usually containerized) dependency: Postgres, Redis,
    a message broker — via Docker Compose, a "services:" block in the CI
    config, or a shared ephemeral test environment
  - seed known state, run tests, tear the container down afterward so the
    next run starts clean
  - runtime target: single-digit minutes; run in a later CI stage than
    unit tests, often only after unit tests pass
```

</div>

Most CI systems (GitHub Actions, GitLab CI, CircleCI) have first-class support for this: a `services:` block that starts a real Postgres or Redis container alongside the job, healthchecked before tests run against it, and destroyed afterward. This isn't a hack — it's the standard, correct way to run integration tests in CI, and it's the reason integration tests are a distinct CI *stage* from unit tests, not just a slower folder in the same test run. Structuring your pipeline as unit tests first, integration tests second means a broken function fails fast in ten seconds instead of two minutes into a database-backed test run.

**Core takeaway:** if a test needs something outside the process to be true — a running database, a real network call, a filesystem with specific pre-existing content — it's not a unit test wearing a disguise; it's an integration test, and your CI pipeline needs to provision for it explicitly rather than pretend it's free.

### Core vs. Pro: where this changes with scale

At small-team scale, "provision the dependency" might mean a single `docker-compose.yml` your test suite already assumes is running, or a service container block in one pipeline file. At organization scale, with dozens of services each needing their own database, cache, and downstream dependencies, the question stops being "how do I start a Postgres container" and becomes an architectural one: does every team maintain its own ad hoc test-infrastructure setup (which multiplies maintenance cost and drifts across teams), or does a platform team own a shared, versioned "test infrastructure" toolkit that every service's CI pipeline consumes the same way? That's a Pro-path platform-engineering investment, not a testing question exactly — but it's a direct consequence of taking integration testing seriously at scale, and it previews the platform-engineering material later in this program.

---

## Part 2: Contract Testing

### The problem contract testing actually solves

Imagine a microservices architecture with an **order service** and a **shipping service**. The order service calls the shipping service's API to get a shipping estimate once an order is placed. How do you know, in CI, that a change to either service doesn't break that interaction?

The naive answer is end-to-end testing: spin up both services (and everything each of them depends on), run a real order through the system, and check that shipping estimates come back correctly. That works — for two services. Now generalize: a real microservices architecture might have thirty services, and many pairs of them talk to each other directly. Testing every interacting pair end-to-end means standing up an enormous share of your entire system just to verify one API boundary, for every pull request, in every one of those thirty services' repos. The number of pairwise relationships grows combinatorially as services are added, and the infrastructure cost and runtime of "spin up everything to test one interaction" grows right along with it. This is the reason full E2E-only testing strategies collapse under their own weight as a system grows past a handful of services — not because E2E tests are useless, but because they can't be the *primary* mechanism for verifying every service-to-service interaction at that scale.

<div class="what-is">
<span class="label">What is... contract testing?</span>
Contract testing verifies that a service's API still honors the **contract** its consumers actually depend on — without needing to run the full consumer service, the full provider service, and their entire dependency graphs together. The consumer team writes down, in a machine-checkable format, exactly what it expects from the provider (e.g. "a POST to /shipping-estimate with this shape of body returns a response containing an `estimated_days` integer field"). That expectation, the **contract**, gets checked two ways, independently and cheaply: the consumer's code is tested against a lightweight stand-in (a mock or stub) that behaves according to the contract, and the *provider's* real API is verified, in its own CI pipeline, against that same contract — with no need to spin up the consumer at all.
</div>

Concretely: the shipping service's CI pipeline runs a contract test that replays the order service's actual expectations against its real, running API — "if I send this request shape, does the real response still contain `estimated_days` as an integer, still return a 4xx on a missing address field, still nest fields where the contract says they're nested." If the shipping team changes the response shape (renames `estimated_days` to `days_to_deliver`, say) in a way that breaks what the order service actually depends on, that contract test fails in the shipping service's own CI pipeline — before it's ever deployed, and without the order service needing to be running anywhere. This is precisely the failure mode contract testing catches that unit tests inside the shipping service alone would miss: the shipping service's own tests would happily pass a rename, because nothing internal to that service is broken. Only a check *against the consumer's actual expectations* catches it.

Tools like Pact are built specifically around this pattern — the consumer team publishes contracts (sometimes generated automatically from running the consumer's tests against a mock provider) to a shared broker, and every provider's CI pipeline verifies its real API against every contract that names it, on every change.

<div class="real-world">
<span class="label">Where contract testing sits relative to the pyramid</span>
<ul>
<li>Contract tests aren't a replacement for unit tests (they don't test business logic in isolation) or for all end-to-end tests (you still want a handful of true E2E smoke tests for the system's most critical paths) — they're a specific answer to the "N services × N services" scaling problem for interaction correctness.</li>
<li>The Pro-path project for this session asks you to design exactly this: a contract between an order service and a shipping service, verified without standing up both.</li>
</ul>
</div>

---

## Part 3: The Flaky Test Problem

### What actually makes a test flaky

<div class="what-is">
<span class="label">What is... a flaky test?</span>
A <strong>flaky test</strong> is a test that produces different results (pass or fail) across multiple runs, with no change to the code under test. The defect isn't in the production code — it's in the test itself, or in an assumption the test silently depends on that isn't actually guaranteed.
</div>

Four causes account for the overwhelming majority of flaky tests in real codebases:

- **Timing dependencies.** A test starts an async operation and waits a fixed amount of time (`sleep(2)`) before checking the result, assuming 2 seconds is always enough. It usually is — until CI runs on a loaded shared runner, or the operation happens to take 2.3 seconds this one time, and the test fails for a reason that has nothing to do with correctness.
- **Shared, leaking state between tests.** A test mutates a module-level list, a class attribute, or a database row that another test also reads or writes, and the outcome of one test now depends on what ran before it — meaning the suite passes in one execution order and fails in another, even though nothing about the "logic under test" changed.
- **Real network calls.** A test hits a real external API or a real third-party service instead of a mock or a local stub. It fails whenever that network path is slow, rate-limited, or briefly unavailable — none of which has anything to do with whether your code is correct.
- **Unordered collections compared incorrectly.** A test builds a `set` or a `dict` (or reads from an API that doesn't document key ordering) and then asserts on it in a way that assumes a specific iteration order the language never actually promised. In CPython, dicts preserve insertion order since 3.7, but sets do not guarantee any order at all — asserting `list(some_set) == [1, 2, 3]` is a coin flip disguised as a deterministic check.

### Why flaky tests are dangerous, not just annoying

Here's the point worth being blunt about. The common instinct — "oh, that test is just flaky, re-run the job" — feels like a harmless, pragmatic shortcut. It is not harmless. It is a direct training signal to every engineer who sees a red CI check: *a failing test does not necessarily mean something is wrong.* Once that belief takes hold, engineers stop reading failures carefully. They click re-run, and if it goes green, they merge. That habit is exactly the mechanism by which a **real** regression — a genuine bug this same test would have correctly caught — gets waved through as "probably just flakiness" and ships to production. The flaky test doesn't just fail to catch bugs itself; it actively erodes the team's trust in every other test in the suite, including the ones that are working perfectly. This is the actual cost, and it compounds: the longer a known-flaky test sits unaddressed, the more normalized "just re-run it" becomes as a general reflex, applied indiscriminately to failures that are and aren't actually flaky.

That said, the honest, complete answer isn't "always immediately fix every flaky test at any cost" either — that's unrealistic advice nobody actually follows under real deadline pressure, and pretending otherwise doesn't help you make better decisions. There are three legitimate responses, and picking the right one is a judgment call, not a fixed rule:

- **Fix it.** The default, correct response whenever the root cause is identifiable and the fix is proportionate to the test's value — which, per the worked example below, is very often true and doesn't require heroic effort.
- **Quarantine it.** Explicitly mark the test as known-flaky (most CI systems and test runners support this — a skip marker, a separate "quarantine" job that runs the test but doesn't block merges on its result) while someone investigates. The critical word is *explicitly*: a quarantined test is tracked, visible, and has an owner, which is entirely different from a test everyone silently learns to ignore. Quarantine without follow-through decays right back into the same trust-eroding pattern it was meant to prevent.
- **Delete it.** If a test is flaky, low-value, and nobody can justify the engineering time to fix it properly, deleting it is sometimes the honest answer — a flaky test that stays in the suite forever, unfixed and unquarantined, is worse than no test at all, because it actively teaches people to distrust the whole suite while contributing negative signal.

What's never a legitimate long-term response is the fourth, unstated option: leaving it flaky, unquarantined, and unfixed indefinitely, with "just re-run it" as the standing operating procedure. That's the cultural failure mode this section is naming directly, because it's exceptionally common and rarely named out loud in the moment it's happening.

---

## Part 4: A Worked Example — Diagnosing and Fixing Real Flakiness

Consider this test, taken from a (deliberately broken) suite testing a background job queue:

<div class="code-window-note">

```python
# BEFORE — flaky
import time

def test_job_completes():
    queue = JobQueue()
    queue.submit(slow_job)
    time.sleep(0.5)                 # <-- assumes 0.5s is always enough
    assert queue.status(slow_job.id) == "done"
```

</div>

This passes reliably on a fast, unloaded machine. It fails intermittently on a busy shared CI runner, or the first time `slow_job` takes 0.6 seconds instead of the usual 0.3 — a timing dependency, exactly the first category above. Running it 50 times on a loaded runner might produce 3–5 failures with no code change at all, which is the empirical signature of flakiness: reasoning through it, the sleep duration and the job's actual runtime are two independent, uncorrelated random variables, and any fixed sleep is a bet that one will always beat the other. It's a bet that eventually loses.

The fix is not a longer sleep — that just narrows the odds of failure without eliminating the actual defect, and it makes every CI run slower for a benefit that's still fundamentally probabilistic. The correct fix replaces the fixed wait with a **polling wait condition** that checks repeatedly, up to a real timeout, and fails deterministically and immediately once that timeout is exceeded:

<div class="code-window-note">

```python
# AFTER — deterministic
import time

def wait_until(condition_fn, timeout=5, interval=0.05):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition_fn():
            return True
        time.sleep(interval)
    return False

def test_job_completes():
    queue = JobQueue()
    queue.submit(slow_job)
    assert wait_until(lambda: queue.status(slow_job.id) == "done", timeout=5), \
        f"job did not complete within timeout, last status={queue.status(slow_job.id)}"
```

</div>

This is genuinely deterministic in the sense that matters: it no longer depends on guessing a duration. It succeeds as soon as the real condition is true (often faster than the old fixed sleep, since most runs don't need the full 5 seconds), and it fails only when the job actually takes longer than a generous, deliberately-chosen timeout — a real failure, not a coin flip. The exercise for this session hands you this exact bug, plus two more (an order-dependent test caused by shared mutable state, and a set-ordering assertion), to diagnose and fix the same way: identify which of the four root causes is at play, and apply the fix that removes the non-determinism rather than papering over it with a bigger number.

---

## Part 5: Managing Flaky-Test Debt at Architect Scale

At the scale of a handful of pipelines, "quarantine it and file a ticket" is a manageable, informal process. At the scale of hundreds of CI pipelines across an organization, flaky-test management has to become a deliberate system, or it silently becomes exactly the ignored-failure culture Part 3 warned about, just distributed across every team instead of one.

Organizations operating at this scale generally invest in:

- **Flakiness tracking as a first-class metric.** Test results are recorded historically (not just pass/fail for the current run), so a test that fails intermittently across many runs — without a correlated code change — gets automatically flagged as a flakiness candidate, rather than relying on an engineer noticing the pattern by memory across unrelated pull requests.
- **Automated quarantine systems.** A test crossing a flakiness threshold gets automatically moved out of the merge-blocking suite and into a tracked, still-running-but-non-blocking quarantine lane, with an owning team assigned and a visible dashboard — so quarantine remains the deliberate, tracked, previous section's version of the word, not silent tolerance.
- **A real trade-off, made explicitly rather than by default.** Blocking every merge on every test passing maximizes trust in a green CI run, but a single flaky test anywhere in a large dependency graph can then block unrelated teams' merges — a Flow problem, in Three Ways terms. Never blocking on flaky tests protects Flow but re-opens the trust erosion problem from Part 3. The actual architect-level answer is rarely "always block" or "never block" — it's investing in the tracking and quarantine infrastructure above specifically so the org isn't forced to choose between those two bad extremes for every single flaky test, on an ad hoc basis, under deadline pressure.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Unit tests need nothing external and run in parallel in seconds; integration tests need a real (often containerized) dependency and belong in a distinct, slower CI stage.</li>
<li>Contract testing verifies a provider's API against a consumer's actual expectations without running both full services — solving the combinatorial cost of pairwise E2E testing in a microservices system.</li>
<li>Flaky tests come from timing assumptions, shared state, real network calls, and unordered-collection assertions — and they're dangerous because they teach engineers to distrust CI itself, letting real failures slip through.</li>
<li>Fix, quarantine (explicitly and visibly), or delete are all legitimate responses to a flaky test; silently tolerating it with "just re-run it" is the actual failure mode.</li>
<li>At scale, flaky-test management needs historical tracking and automated quarantine systems — the trade-off between blocking merges and protecting Flow is real and has to be engineered around, not wished away.</li>
</ul>
</div>

---

## Points to Remember

- **Unit and integration tests differ in CI infrastructure requirements, not just in scope** — unit tests need nothing external and run fast and parallelized; integration tests need a real, often containerized dependency and belong in a distinct, slower pipeline stage.
- **Contract testing verifies a provider's API against what its actual consumers depend on**, without spinning up the full consumer or provider stack — solving the combinatorial explosion of pairwise E2E tests in a microservices architecture.
- **Flaky tests are caused by non-determinism**: timing assumptions (fixed sleeps), shared mutable state between tests, real network calls, and incorrect assumptions about collection ordering.
- **Flaky tests are dangerous, not just annoying** — they train engineers to distrust CI failures generally, which is the exact mechanism that lets a real regression slip through unnoticed.
- **Fix, quarantine, or delete are all legitimate responses** — quarantine must be explicit and tracked, not a silent, permanent "just re-run it."
- **The worked fix replaces a fixed sleep with a polling wait-condition with a real timeout** — genuinely removing the timing dependency instead of just making the coin flip less likely to come up wrong.
- **At organization scale, flaky-test debt needs historical tracking and automated quarantine systems**, because the trade-off between blocking merges (protects trust, hurts Flow) and never blocking (protects Flow, erodes trust) can't be resolved well on an ad hoc, per-test basis.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-03/session-3.3-quiz.md`](../../assessments/quizzes/week-03/session-3.3-quiz.md) · Answer key: [`assessments/answer-keys/week-03/session-3.3-quiz-answers.md`](../../assessments/answer-keys/week-03/session-3.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"What's the actual difference in how a CI pipeline should run unit tests versus integration tests?"*
2. *"Explain contract testing to someone who's only used unit and end-to-end tests. What problem does it solve that neither of those solves well?"*
3. *"A teammate says 'that test is just flaky, re-run it' about a failing CI check. How do you respond, and why does this matter beyond just this one test?"*
4. *"Walk through a real flaky test you've seen (or the sleep()-based one from this session) — what made it non-deterministic, and how did the fix actually remove that non-determinism instead of just reducing its odds?"*
5. *"How would you track and manage flaky-test debt across an organization with hundreds of CI pipelines, and what's the actual trade-off in deciding whether flaky tests should block a merge?"*

## Core path — guided activity

**Diagnose and fix a genuinely flaky pytest suite.** You'll be handed three real flaky tests — a `time.sleep`-based race condition, a test relying on set/dict ordering, and a test with shared mutable state leaking between test functions — and asked to diagnose the specific root cause of each and rewrite them to be deterministic. Full instructions: [`codebase/exercises/week-03/session-3.3/`](../../codebase/exercises/week-03/session-3.3/).

## Pro path — extended challenge

Design a contract test between two services you define — an order service and a shipping service — that verifies the contract between them without spinning up either service in full. Full instructions in the project page for this session.

## What's next

Session 3.4 — **CI for Machine Learning** — extends everything in this chapter to a harder case: data and model versioning, model validation gates, and what "reproducible" even means when a training run involves randomness by design.
