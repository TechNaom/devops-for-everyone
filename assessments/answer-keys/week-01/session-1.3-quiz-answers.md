# Session 1.3 Quiz — Answer Key

Reference: [`weeks/week-01-foundations/session-1.3-version-control-at-scale.md`](../../../weeks/week-01-foundations/session-1.3-version-control-at-scale.md)

---

**1. Answer: C — `hotfix/*`**

`hotfix/*` branches are cut directly from `main` (not from `develop`) specifically so an urgent production fix doesn't need to wait for, or get entangled with, whatever in-progress feature work currently sits in `develop`. Once resolved, the fix merges into both `main` (so it ships immediately) and `develop` (so the fix isn't lost the next time `develop` is released) — forgetting that second merge is a classic source of a "fixed" bug reappearing in the next release.

---

**2. Model answer**

GitFlow's feature branches solve "how do we keep unfinished work out of what ships" through **isolation in version control** — the code lives on a separate branch until it's done, and only merges when complete. Trunk-based development still needs to solve the same underlying problem (unfinished work must not reach users), but it solves it through **isolation in behavior, not in version control** — feature flags let the code merge into trunk (and get integrated, tested, and even deployed) while it's still incomplete, because the flag keeps it inert/invisible until it's ready. This is what lets trunk-based teams merge constantly without exposing half-built features: the "not ready yet" problem is handled by a runtime switch instead of by keeping the code out of the shared branch.

Look for: the candidate distinguishes *version-control isolation* from *runtime/behavioral isolation*, and doesn't just restate "flags hide unfinished features" without connecting it back to why trunk-based development specifically needs this substitute.

---

**3. Answer: B — Making a change that spans many projects/services atomically, in one commit**

A is actually more true of polyrepo (independent release schedules per repo). C is false — monorepos still need CI, often more sophisticated CI than a single-project repo, precisely because of scale. D is false — a monorepo says nothing about total code volume, only about how many repositories that code is split across.

---

**4. Model answer**

Long-lived feature branches (3–4 weeks) mean each branch accumulates a large amount of divergence from `develop` before merging, and other teams' changes are landing in `develop` throughout that entire window — this is exactly the "isolation duration" and "batch size" factors from Part 1 compounding, and it's the direct cause of the monthly day-long merge conflicts. A model built around month-long isolation windows structurally cannot support "several times a week" deployment, because GitFlow ties deployment to release-branch events, and each release event has to absorb weeks of accumulated divergence at once.

The fix isn't "resolve conflicts faster" — it's changing the model: move toward trunk-based development, where feature work is broken into small increments landing within a day or two (using feature flags to hide incomplete work), so each merge deals with a day's worth of divergence instead of a month's. That directly reduces both the isolation duration and the batch size driving the conflict pain, and removes the release-branch bottleneck that currently caps deployment frequency.

Look for: the answer should name isolation duration/batch size explicitly (or clearly paraphrase them) as the mechanism, not just say "GitFlow is slow, switch to trunk-based."

---

**5. Model answer**

**Advantage:** each service can be versioned, tested, and deployed entirely independently, on its own schedule, with its own access control and CI tuned to its own needs — which is the whole point of a microservices architecture (services evolving independently of one another), and a polyrepo enforces that independence structurally rather than relying on discipline within a shared repo.

**Cost:** a change that needs to span multiple services (a shared library's API changing, a security fix that needs to land everywhere) can't be a single atomic commit — it becomes publishing a new library version and then opening, reviewing, and merging a separate PR in every dependent repo, each on that repo's own schedule, which is a real coordination tax especially when the change is urgent.

Any one clearly-explained advantage and one clearly-explained cost from the chapter (or a reasonable equivalent) should count.

---

**6. Model answer**

Questions mapped to the three framework factors:

- **Team size/structure:** "Are these 300 engineers organized as many genuinely autonomous teams with their own release cadences and ownership boundaries, or is it more a few large teams working across shared surface area?" (Many small autonomous teams push toward polyrepo; fewer, more entangled teams push toward monorepo.)
- **Deployment frequency/independence needs:** "Do teams need — or want — to deploy on fully independent schedules, or does most of what ships actually require coordinating across more than one team's code anyway?" (Real independent deployability is a polyrepo strength; frequent cross-cutting releases favor a monorepo's atomicity.)
- **Cross-team dependency patterns:** "When a shared library, schema, or internal API changes, how often does that change need to fan out and be adopted by many other teams at once, versus staying behind a stable, narrow, versioned interface that other teams consume on their own time?" (Frequent, wide fan-out favors monorepo's atomic commits; narrow stable interfaces favor polyrepo's isolation.)

A strong answer names all three factors (even if phrased differently) and explains, for at least one, which answer would push the recommendation in which direction — not just listing generic questions with no connection to a resulting decision.
