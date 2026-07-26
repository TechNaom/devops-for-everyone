# Session 3.2 Quiz: Designing a Build Pipeline

Six questions, mixed format. Answer from memory first, then check against
[`session-3.2-quiz-answers.md`](../../answer-keys/week-03/session-3.2-quiz-answers.md).

---

**1. (Multiple choice)** A pipeline currently runs its full `pytest` suite before its linter. What's the main problem with that ordering?

A. Linters can't run after tests have executed
B. It violates fail-fast — a trivial style or type error now costs the full test suite's runtime to surface, instead of seconds
C. Test results become nondeterministic if lint hasn't run first
D. Docker layer caching stops working if lint runs last

---

**2. (Short answer)** A team caches its dependency directory under a fixed key, `deps-cache-v1`, with no reference to the lockfile anywhere. Explain concretely what goes wrong the first time someone bumps a package version in the lockfile after this caching is in place — and why the build doesn't visibly fail when it happens.

---

**3. (Scenario)** You're designing the cache key for a Node.js pipeline's `npm ci` step. Which of the following is the strongest key, and why?

A. `npm-cache`
B. `npm-${{ runner.os }}`
C. `npm-${{ runner.os }}-${{ hashFiles('package-lock.json') }}`
D. `npm-${{ github.run_id }}`

---

**4. (Short answer)** Define a "build artifact" precisely — not just "the thing a build produces" — and explain why immutability is part of that definition, not an optional nice-to-have.

---

**5. (Scenario)** A team's pipeline builds a fresh Docker image from source separately for the staging deploy and again for the production deploy, from the same git tag. A production incident occurs that never reproduced in staging. A teammate says "that's impossible, it's the same commit." Explain why it's not actually impossible, and what pipeline design change would close the gap going forward.

---

**6. (Scenario)** You're the architect for a platform supporting 40 different teams' pipelines, and you're deciding whether to stand up a shared, organization-wide build-artifact cache. Name one concrete benefit and one concrete risk of doing so, and describe what kind of thing you'd cache there versus what you'd deliberately avoid caching there.

---

*Full answer key with model answers: [`assessments/answer-keys/week-03/session-3.2-quiz-answers.md`](../../answer-keys/week-03/session-3.2-quiz-answers.md)*
