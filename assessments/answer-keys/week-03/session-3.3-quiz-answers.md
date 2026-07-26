# Session 3.3 Quiz — Answer Key

---

**1.** **B** — integration tests need a real, often containerized dependency
(a database, cache, or message broker) provisioned and healthchecked before
the tests can run against it, which takes real setup time and infrastructure
unit tests don't require. Running unit tests first, as their own fast stage,
means a broken function fails in seconds instead of minutes into a
database-backed test run. (A and C are false claims; D describes a
limitation CI systems don't actually have.)

---

**2.** Full end-to-end testing of every interacting pair of services requires
standing up both services (and, transitively, much of what each of them
depends on) just to check one API boundary — and the number of
service-to-service relationships that could need this grows combinatorially
as services are added, not linearly. At 30 services, that becomes an
enormous, slow, expensive testing surface to run repeatedly for every pull
request in every repo. The alternative this session covers is **contract
testing**: verifying a provider's real API against a machine-checkable
record of what its consumers actually depend on, without running the full
consumer or provider stack together.

---

**3.** A **contract test**, run in the shipping service's own CI pipeline,
would have caught this. The order service's actual expectations (e.g. "the
response must contain an `estimated_days` integer field") are recorded as a
contract, and the shipping service's CI pipeline replays requests matching
that contract against its own real, running API and checks the real
response against it — entirely within the shipping service's own test run.
It never needs to start the order service at all; it only needs the
contract document describing what the order service depends on. The rename
would fail that check immediately, before the change is ever deployed.

---

**4.** **D** — `2 + 2 == 4` is a pure, deterministic computation with no
external dependency, timing assumption, shared state, or ordering
assumption; it will pass identically every time, on every machine, forever.
A, B, and C are the textbook flaky-test root causes covered in this session:
unordered-collection assumptions, timing/sleep-based waits, and shared
mutable state leaking between tests, respectively.

---

**5.** The specific danger isn't the wasted time of re-running a job — it's
that "just re-run it" trains every engineer who sees that failure to
associate a red CI check with "probably nothing," not "something is broken."
Once that association takes hold broadly across a team, engineers stop
reading failures carefully in general, click re-run reflexively, and merge
once it goes green — including on failures that are genuine regressions the
test suite correctly caught. The flaky test doesn't just fail to do its own
job; it actively erodes trust in every other test in the suite, which is the
mechanism by which a real, serious bug eventually ships to production
because "that's probably just flaky" got applied to it too.

---

**6.** At the organizational level, this calls for making flakiness a
tracked, first-class metric rather than something individual engineers
notice or don't: recording historical pass/fail results per test (not just
the current run) so a test that fails intermittently with no correlated code
change gets automatically flagged, and building an automated quarantine
system that moves flagged tests into a tracked, non-merge-blocking lane with
an assigned owning team and a visible dashboard — so "quarantined" stays
deliberate and visible rather than becoming silent, permanent tolerance.
The trade-off to navigate explicitly: blocking every merge on every test
passing maximizes trust in a green build, but lets one flaky test anywhere
in a large dependency graph block unrelated teams' unrelated work (a Flow
problem). Never blocking on flaky tests protects Flow but reopens the
trust-erosion problem directly. The right answer is rarely "always block" or
"never block" as a blanket policy — it's investing in tracking and
quarantine infrastructure specifically so that choice isn't being made ad
hoc, under deadline pressure, for every individual flaky test as it appears.
