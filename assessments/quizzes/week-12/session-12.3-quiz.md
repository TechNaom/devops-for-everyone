# Session 12.3 Quiz: Fine-Tuning Pipelines in Production

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.3-quiz-answers.md`](../../answer-keys/week-12/session-12.3-quiz-answers.md).

---

**Q1. (Multiple choice)** Why is "the model" an insufficient unit of versioning for a production fine-tuning pipeline?

A. Model files are too large to store multiple versions of
B. It collapses four independently-changing inputs — dataset, base model, hyperparameters, checkpoint — into one opaque artifact, making it impossible to trace what actually changed when something regresses
C. Only the checkpoint hash actually matters; the other three never affect behavior
D. Version numbers for models are not supported by most registries

---

**Q2. (Short answer)** Explain the difference between an eval gate and an eval dashboard, and why ferrovia's incident happened specifically because it had the second thing, not the first.

---

**Q3. (Fill in the blank)** In the ferrovia incident, self-harm-adjacent recall dropped from 88% to __________%, a regression invisible in the aggregate accuracy number because that category was only about 3% of the eval set's volume.

---

**Q4. (Scenario)** A candidate fine-tune shows an aggregate accuracy improvement of +2 points over the current champion. One category, flagged `critical` in the gate policy, shows a 15-point recall regression — far beyond its tolerance. Using the rule ordering this session argues for, what should the gate's verdict be, and why does the aggregate improvement not change that verdict?

---

**Q5. (Multiple choice)** Why did ferrovia's rollback from v14 back to v13 take only 11 minutes once triggered?

A. v13's weights were small enough to retrain from scratch quickly
B. v13 had stayed registered and warm as the prior champion, so rollback was "promote the previously registered version" instead of reconstructing it from training logs
C. The eval gate automatically reverted the promotion after 9 days
D. v14 and v13 shared the same checkpoint, so no actual model swap was needed

---

**Q6. (Short answer)** Why doesn't a pre-promotion eval gate make Session 8.5's post-promotion canary rollout redundant, or vice versa? What different class of failure does each one catch?
