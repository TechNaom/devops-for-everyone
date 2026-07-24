# Session 1.1 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

The wall of confusion is a structural/cultural phenomenon, not a literal technical boundary. It describes what happens when Dev (rewarded for shipping change) and Ops (rewarded for stability) are split into separate teams with separate incentives, tooling, and reporting chains, and work is handed over the wall between them with minimal shared context. If a learner picks A, C, or D, it's worth checking whether they're thinking of "DevOps" as a technical/security concept rather than an organizational-culture one — that's the misconception to correct before moving on.

---

**2. Grading guidance — look for these three, correctly matched:**

- **Flow (First Way):** optimizing the performance of the *entire* system/value stream from commit to production, not any single team or stage in isolation. Local optimization of one stage (e.g., making Dev faster without addressing a QA bottleneck) doesn't speed up the whole system.
- **Feedback (Second Way):** building fast feedback loops in both directions so problems are caught and understood as close as possible, in time and information, to the change that introduced them (CI checks, staging, production alerting tied to SLOs).
- **Continual Learning and Experimentation (Third Way):** a culture that treats failure as an input to learning, via blameless review, rather than an event to assign individual blame for.

Full credit requires all three names correct and roughly correct one-sentence descriptions. Partial credit if the names are right but the description of one is muddled (e.g., confusing Feedback with Continual Learning is a common mix-up worth flagging — Feedback is about *speed and proximity of signal*, Continual Learning is about *what the organization does with failure once it happens*).

---

**3. Answer: A**

This is a textbook Flow violation: optimizing one team's local metric (code review speed) without addressing the actual constraint on the whole pipeline (QA's unchanged regression-testing throughput) doesn't make releases faster — it just moves the backlog to sit in front of QA instead. It's not a Feedback problem (nothing here is about alerting or signal speed) or a Continual Learning problem (no incident or postmortem is described) — the giveaway is that this is about pipeline *throughput*, which is Flow's domain.

---

**4. Grading guidance**

A strong answer explains that a blame-oriented postmortem process teaches engineers to hide, minimize, or avoid reporting problems rather than surface them — since surfacing an incident now carries personal career risk. This directly undermines Feedback (people stop reporting the early warning signs of the *next* incident because doing so is punished) and starves Continual Learning of its raw material (an honest account of what actually happened and why). Over time, this produces an organization that looks stable on paper but is actually accumulating unaddressed risk, because the people closest to problems have a strong incentive to stay quiet about them.

A blameless alternative should include: the postmortem's stated goal is understanding systemic contributing factors, not identifying who to discipline; the write-up focuses on process and tooling gaps (e.g., "there was no load test gating this deploy," "the on-call runbook didn't cover this failure mode") rather than individual actions; and the output is a set of concrete, assigned follow-up actions to close those systemic gaps — which Session 1.5 covers in full depth.

Partial credit if the answer identifies that blame is counterproductive but doesn't connect it back to Feedback/Continual Learning specifically, or doesn't describe what the blameless alternative concretely looks like (not just "don't blame people").

---

**5. Answer: C**

Grading guidance for the "why the others are myths" portion:

- **A is a myth** because DevOps describes practices and culture, not a role — naming one person or team "the DevOps team" can quietly recreate the wall of confusion with a new boundary drawn around that team.
- **B is a myth** because those tools are common *implementations* of DevOps practices, not the practice itself — you can run Kubernetes and CI/CD with a rigid, siloed, blame-oriented culture and have missed the point entirely, and conversely a team with none of those specific tools can still be practicing genuine Flow/Feedback/Continual Learning.
- **D is a myth** because the actual model is *shared* ownership and *shared* context between developers and operations expertise, not operations knowledge being eliminated and dumped entirely onto developers with no support.

Full credit requires C selected and at least two of the three myths correctly explained (not just labeled "wrong").

---

**6. Grading guidance**

A strong answer identifies this as most likely **data or concept drift** — the real-world input distribution the model is now seeing has shifted away from what it was trained and evaluated on, degrading output quality even though no code or deployment changed. It should note this doesn't fit the classic "did this change break something" DevOps question because there's no discrete change event to point to in a `git diff` or deploy log — the "change" is a gradual shift in the world the model is operating in, not a shift in the software itself.

A strong answer should also connect this back to Part 4's framing: this is exactly the kind of new tension point the AI/ML lifecycle introduces on top of classic DevOps — code, training data, learned weights, and evaluation methodology can each independently change a model's real-world behavior, which is why AI-era practice needs feedback loops built specifically to detect *drift*, not just code regressions (Session 1.4 covers this in depth). Partial credit if "drift" isn't named explicitly but the answer correctly reasons that the input data or real-world conditions must have changed since no code did.
