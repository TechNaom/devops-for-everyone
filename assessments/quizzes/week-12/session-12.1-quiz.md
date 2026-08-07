# Session 12.1 Quiz: The Model Lifecycle, End to End

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-12.1-quiz-answers.md`](../../answer-keys/week-12/session-12.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What is the primary purpose of a "gate" between two stages of the model lifecycle (e.g. candidate → staging, staging → production)?

A. To slow down releases so the platform team looks busy
B. To require a specific, checkable condition is cleared before the model can move forward — the same principle CI applies to a code merge, one stage earlier
C. To give the ML team a chance to rename the model file
D. To satisfy a compliance checkbox with no functional effect on what ships

---

**Q2. (Short answer)** atlas-freight's original `eta-predictor` was shipped straight from a notebook via `scp`, with no registry entry and no linked training run. Explain specifically what this cost them during the incident — not just "it was bad practice," but what concretely became impossible to do quickly, and why.

---

**Q3. (Fill in the blank)** A model registry entry for a production model should link to a specific __________ — the exact dataset version, code commit, and hyperparameters that produced that artifact.

---

**Q4. (Scenario)** Two models are both currently serving production traffic. Model A was last validated 40 days ago; Model B was last validated 214 days ago, against a 90-day re-validation policy. Model B has had zero user complaints and no visible errors. Is Model B's "still running fine" status evidence that it's still meeting the bar it was promoted on? Why or why not?

---

**Q5. (Multiple choice)** Why did atlas-freight's second, similar regression get rolled back in 4 minutes instead of 6 hours 40 minutes?

A. The second regression was a smaller, easier bug to diagnose
B. The team had more engineers available on-call the second time
C. Rolling back became "promote a known-good registered version" instead of "reconstruct an artifact from git history and guesswork," because a real registry entry with a linked training run now existed
D. They switched to a faster deployment tool

---

**Q6. (Short answer)** Should every model in a fleet get the same re-validation cadence (e.g. a uniform 90 days)? What should actually drive that decision?
