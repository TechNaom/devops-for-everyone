# Session 11.1 Quiz: DevSecOps Fundamentals

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-11.1-quiz-answers.md`](../../answer-keys/week-11/session-11.1-quiz-answers.md).

---

**Q1. (Multiple choice)** What does "shift left" mean in "shift-left security"?

A. Running security checks on a slower schedule, once per release
B. Moving security checks earlier in the software delivery lifecycle — into the editor, CI, and code review — instead of after code is built or deployed
C. Moving the security team's desks closer to the engineering team
D. Replacing all manual security review with automated tools entirely

---

**Q2. (Short answer)** A payments company turns on a SAST scanner's full default ruleset (2,000+ rules) in blocking mode against a five-year-old, 60,000-line codebase, on day one, with no curation. Explain specifically what happens to (a) merge times, (b) developer behavior around the tool, and (c) the central security team's workload — and why none of this is a rare misconfiguration.

---

**Q3. (Fill in the blank)** SAST scans your own source code, SCA scans your __________, and secret scanning looks for live credentials committed to git history — three structurally different questions.

---

**Q4. (Scenario)** A curated SAST blocking rule set is evaluated against net-new code only (the PR's actual diff), not the whole file. A pull request touches a file that already has a pre-existing, unrelated SAST finding from before this PR existed. Should that pre-existing finding block this PR? Why or why not, and why does the same logic not apply to a hardcoded secret found in that same pre-existing code?

---

**Q5. (Multiple choice)** Why should a blocking policy require both critical severity AND an available fix before blocking on an SCA (dependency) finding?

A. Critical-severity findings are always false positives without a fix
B. Blocking on a CVE with no available upgrade path stalls the PR indefinitely with no way to resolve it, while providing no additional security benefit over tracking it as advisory
C. SCA tools cannot detect severity accurately without a fix being available
D. Fix availability is required by most compliance frameworks regardless of severity

---

**Q6. (Short answer)** What specific organizational bottleneck does the security champions model solve, and why doesn't simply hiring more people onto the central security team solve the same problem in the same way?
