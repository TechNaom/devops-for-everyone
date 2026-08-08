# Session 13.3 Quiz: Capstone Build Day I

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-13.3-quiz-answers.md`](../../answer-keys/week-13/session-13.3-quiz-answers.md).

---

**Q1. (Multiple choice)** What does "reproducible from a clean state" actually require?

A. A written runbook describing the manual steps to rebuild the environment
B. The same fixed command sequence (e.g. terraform apply + a GitOps sync), run from nothing, producing the identical running system every time, with no step depending on anyone's memory
C. A backup snapshot of the cluster taken before any incident
D. A team member who remembers how the environment was originally set up

---

**Q2. (Short answer)** Explain what `selfHeal: true` does in a GitOps Application manifest, and why it matters more than just "nice to have."

---

**Q3. (Fill in the blank)** The team that skipped GitOps ended up with __________ different live configurations across supposedly identical replicas, and lost __________ minutes reconstructing what was actually running — time cut directly from the __________ milestone's budget.

---

**Q4. (Scenario)** A team's M2 implementation instructs the model, via its system prompt, "never call any tool other than get_account_status." They consider this sufficient enforcement. Explain specifically why this is not the same as infrastructure-layer enforcement, and what M2's acceptance bar is actually designed to test.

---

**Q5. (Multiple choice)** Why does M1's acceptance bar require both a functional check (recall@5) and a reproducibility check, rather than just the functional one?

A. Because two checks always look more rigorous than one
B. A team can hit the functional number with a hand-patched, undocumented deployment; the moment anyone needs to rebuild the environment, the undocumented state becomes the actual blocker — a working system isn't the same claim as a reproducible one
C. Because recall@5 alone is too easy to game
D. The reproducibility check is only relevant for production environments, not capstones

---

**Q6. (Short answer)** List M1's four artifacts and briefly explain what job each one does that the others can't substitute for.
