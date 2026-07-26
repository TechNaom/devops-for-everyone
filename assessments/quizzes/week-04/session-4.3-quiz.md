# Session 4.3 Quiz: Container Security

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** By default, unless a Dockerfile explicitly configures it otherwise, what account does the main process inside a container run as?

A. A randomly generated UID with no special privileges
B. `root` (UID 0)
C. The same UID as whoever ran `docker build`
D. `nobody`

---

**2. (Short answer)** Explain why a container escape or kernel-level container vulnerability represents a genuinely different — and often worse — category of risk than a typical application-level vulnerability, referencing what container isolation actually shares with the host.

---

**3. (Scenario)** A team switches one of their services from a full `ubuntu:latest` base image to a distroless-style base with no shell and no package manager. Their application code doesn't change at all. Explain what security benefit this switch actually provides, and name one real operational cost it introduces.

---

**4. (Multiple choice)** What does a container image vulnerability scanner fundamentally do?

A. It rewrites Dockerfiles to automatically add a `USER` instruction
B. It compares the versions of installed packages in an image against known-vulnerability databases
C. It monitors running containers in production for suspicious network traffic
D. It signs an image cryptographically so its origin can be verified

---

**5. (Short answer)** Why should image scanning be wired into CI as a required, automatic gate rather than run manually and occasionally before a release? Connect your answer to how this program has treated CI gates in Week 3.

---

**6. (Scenario)** A container is compromised through a real application-level vulnerability. Compare what an attacker can actually do in two versions of this same container: (a) running as root, on an outdated, full-featured base image that's never been scanned, versus (b) running as a dedicated non-root user, on a minimal, regularly scanned base image. Be specific about what changes and what doesn't.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-04/session-4.3-quiz-answers.md`](../../answer-keys/week-04/session-4.3-quiz-answers.md)*
