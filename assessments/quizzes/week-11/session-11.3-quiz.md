# Session 11.3 Quiz: Supply Chain Security

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-11.3-quiz-answers.md`](../../answer-keys/week-11/session-11.3-quiz-answers.md).

---

**Q1. (Multiple choice)** Which of these best describes what an SBOM records?

A. Which components in a build are currently known to be vulnerable
B. A machine-readable inventory of exactly which components, at which versions, are in a specific build
C. A contractual promise about which dependencies will never be updated
D. The list of CVEs a dependency scanner has flagged so far this month

---

**Q2. (Short answer)** A team's dependency scan came back completely clean on the day a service was built. Four months later, a new CVE is disclosed against a library that service uses. Explain why the original scan's clean result doesn't mean anything about this new CVE, and what specifically an SBOM lets the team do differently in this situation than they could without one.

---

**Q3. (Scenario)** A package is published under a name one character different from a popular, widely-trusted package. It has a clean version history and zero reported CVEs. Would a standard dependency scanner flag it as risky? Explain why or why not, and name the category of risk this represents.

---

**Q4. (Multiple choice)** Which statement about model supply-chain security is correct?

A. A hash check on a downloaded model's weight file, matching what the uploader published, is sufficient to confirm the training process itself was trustworthy
B. Loading a malicious pickle-format model file can execute arbitrary code, even if the code is never explicitly run or imported afterward
C. Safetensors and pickle carry identical security risk, since both are just ways of storing numbers
D. A model that produces plausible-looking outputs during testing can be assumed to be free of a training-data-poisoning backdoor

---

**Q5. (Short answer)** Explain the specific difference between how a malicious pip package causes damage and how a malicious pickle-format model file causes damage. Why does this difference matter for how each risk should be mitigated?

---

**Q6. (Short answer)** Describe a real or realistic scenario in which a compromised or carelessly transferred publishing credential becomes the actual mechanism for a supply-chain attack, and explain why secrets management (Session 11.2) and supply-chain security are connected rather than separate concerns.
