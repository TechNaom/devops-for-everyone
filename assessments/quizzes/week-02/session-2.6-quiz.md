# Session 2.6 Quiz: Week 2 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A host-readiness audit needs to check whether `nvidia-smi` runs successfully on a target machine. Which of the following is the strongest reason to implement this specific check in Python rather than as a Bash one-liner?

A. Python scripts always run faster than Bash scripts
B. Python isn't installed on most Linux servers, so it's a safer default
C. The check needs structured argument handling (a real `--simulate` flag) and needs to parse and compare `nvidia-smi`'s output cleanly, which Python does more naturally than shell string-matching
D. Bash cannot call external commands like `nvidia-smi` at all

---

**2. (Short answer)** Explain why the Bash entry-point script treats its call to `check_gpu_readiness.py` exactly like any other check — recording PASS or FAIL based on the Python script's exit code, not by parsing its printed output. What would break if the Bash script tried to determine success or failure by grepping the Python script's text output instead?

---

**3. (Multiple choice)** Which of the following best describes why a `--simulate` mode belongs inside `check_gpu_readiness.py` itself, rather than only existing as a separate mock used in a test file?

A. It makes the script's real-hardware code path slower
B. It lets the exact same script be run identically by a learner with no GPU, a CI job with no GPU, and an engineer with real GPU hardware — with only a flag distinguishing them
C. Simulate mode is required by every Python script regardless of what it checks
D. It removes the need to ever test the script against a real GPU at all, even before shipping it

---

**4. (Scenario)** An on-call engineer runs a teammate's version of this host-readiness tool. Every check prints "FAIL" somewhere in a forty-line wall of text, in whatever order the checks happened to run, and the script exits 0 regardless of what it found. Using this session's "done well vs. done technically" framing, explain what's actually broken here, and what specifically needs to change before this tool is something the engineer could trust.

---

**5. (Short answer)** Networking fundamentals (Session 2.2) covered DNS, TCP/IP, and load balancers. Give one concrete new check you could add to this host-readiness tool that draws directly on that session's material, and briefly explain what real onboarding gap it would catch that today's checks (port, packages, permissions, systemd, GPU) don't.

---

**6. (Scenario)** A teammate argues the whole tool should just be written in Python, since Python can do everything Bash can do (`subprocess.run` can call `ss`, `df`, and `command -v` just as easily) and it would avoid maintaining two languages. Using this week's Shell Scripting (2.3) and Python for Ops (2.4) material, explain the case for keeping the OS-level checks in Bash anyway, and where you'd concede the teammate has a fair point.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-02/session-2.6-quiz-answers.md`](../../answer-keys/week-02/session-2.6-quiz-answers.md)*
