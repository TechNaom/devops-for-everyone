# Session 3.3 Quiz: Testing Automation in CI

**Instructions:** Answer each question before checking the answer key. Mix of
multiple choice, short answer, and scenario questions.

---

**1. (Multiple choice)** Why do integration tests typically belong in a
separate, later CI stage than unit tests, rather than in the same test run?

A. Integration tests are written in a different programming language
B. Integration tests require a real (often containerized) external
   dependency to be provisioned and healthchecked, which unit tests don't need
C. Integration tests are always fewer in number, so ordering doesn't matter
D. CI systems can't run more than one kind of test in the same job

---

**2. (Short answer)** In a microservices architecture with thirty services,
explain why relying purely on full end-to-end tests to verify every
service-to-service interaction becomes impractical as the number of services
grows, and name the alternative testing technique this session covers that
addresses it.

---

**3. (Scenario)** The `shipping-service` team renames a field in their API
response from `estimated_days` to `days_to_deliver`. Their own unit and
integration tests all still pass, because nothing internal to their service
is broken. What kind of test would have caught that this change breaks the
`order-service`, which depends on the old field name — and specifically, how
does that test catch the problem without needing to run the order service at
all?

---

**4. (Multiple choice)** Which of the following is the LEAST likely root
cause of a flaky test?

A. A test asserts on the exact iteration order of a Python `set`
B. A test uses `time.sleep(1)` and assumes an async operation always
   finishes within that time
C. A test mutates a shared, module-level list that another test in the
   suite also reads
D. A test asserts that `2 + 2 == 4`

---

**5. (Short answer)** Explain why "that test is just flaky, re-run it" is a
genuinely dangerous habit for an engineering team, not merely an annoying
one — what specific failure mode does it enable?

---

**6. (Scenario)** You're an architect responsible for CI health across an
organization with roughly 300 active pipelines. Several teams have started
silently re-running failed jobs without investigating why they failed. What
would you put in place to address this at the organizational level, and what
trade-off do you have to explicitly navigate when deciding whether flaky
tests should be allowed to block a merge?
