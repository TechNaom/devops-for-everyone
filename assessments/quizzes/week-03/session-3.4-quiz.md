# Session 3.4 Quiz: CI for Machine Learning

Mixed format — multiple choice, short answer, and a scenario question.
Answer key: [`session-3.4-quiz-answers.md`](../../answer-keys/week-03/session-3.4-quiz-answers.md)

---

**1. (Multiple choice)** Why does "the training data lives in a shared drive, updated as of some date" fail to count as real data versioning?

A. It's fine — as long as everyone knows roughly when the drive was last updated, that's sufficient provenance.
B. It answers "where is the data" but not "which exact, immutable snapshot trained this specific model" — a shared location can keep changing underneath you with no stable, hashable version to point back to.
C. Shared drives are too slow for training jobs, which is the only real problem with this approach.
D. Data versioning is unnecessary as long as the code is versioned properly.

---

**2. (Multiple choice)** A model validation gate checks a candidate's accuracy against an absolute floor of 75% only, with no regression check against the current production baseline. What real failure does this design miss?

A. Nothing — an absolute floor alone is sufficient to catch every meaningful regression.
B. A candidate scoring 90% when production is currently at 95% would clear the floor easily and merge, even though it represents a real step backward.
C. Absolute floors are unnecessary; only regression checks matter.
D. This design would incorrectly block every candidate that scores above the floor.

---

**3. (Short answer)** Explain why a model validation gate's regression check becomes meaningless if the golden evaluation dataset itself isn't pinned and versioned between runs. Be specific about what's actually being compared in that broken scenario.

---

**4. (Short answer)** A teammate says: "we pinned the random seed in our training script, so re-running it will always produce the exact same model." Explain what's wrong with that claim and name one concrete, real source of non-determinism that survives a fixed seed.

---

**5. (Scenario)** A team builds a CI pipeline for a support-ticket priority classifier. Stage 1 checks that the golden dataset resolves to a pinned version. Stage 2 trains a candidate model. Stage 3 evaluates it against the golden set. Stage 4 gates on accuracy thresholds. One engineer says stage 2 is pointless overhead for a different ticket-classification feature on their team, since that feature just sends a fixed prompt to a pretrained LLM with no training involved at all. (a) Is the engineer right, and why? (b) What should happen to the pipeline for that feature instead?

---

**6. (Multiple choice)** Which piece of metadata should a training run record alongside its resulting model artifact, to make the run's provenance answerable later?

A. Only the final accuracy score — nothing else is needed to reproduce a result later.
B. The code commit SHA only, since that's sufficient to reproduce a model exactly.
C. The code commit, the training data version, the pinned library/framework versions, and the random seed used, if applicable.
D. Nothing needs to be recorded, since training runs are inherently unreproducible and recording metadata wouldn't help.
