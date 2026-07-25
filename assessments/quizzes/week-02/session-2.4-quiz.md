# Session 2.4 Quiz: Python for Ops

**Instructions:** Answer each question before checking the answer key. Mix of
multiple choice, short answer, and scenario questions.

---

**1. (Multiple choice)** A script needs to parse a JSON file of service
records, check each service's health endpoint, and produce a structured
pass/fail summary distinguishing three different kinds of failure. Which
statement best describes why this is a "should have been Python" case?

A. Bash cannot make HTTP requests under any circumstances
B. Python is always faster at runtime than Bash for any script
C. The task involves structured records and multiple distinct failure modes, which fight Bash's string/array model and are native to Python's data structures and `try/except`
D. Bash scripts cannot be version-controlled in Git

---

**2. (Short answer)** In `argparse`, what is the difference between a
positional argument and an optional argument (flag), and what determines
which one you should use for a given piece of input to a CLI tool?

---

**3. (Multiple choice)** Which of the following is the safest way to run an
external command when part of the command (e.g. a path) comes from a
CLI argument or config value that isn't fully trusted?

A. `subprocess.run(f"du -sh {path}", shell=True)`
B. `os.system(f"du -sh {path}")`
C. `subprocess.run(["du", "-sh", path])`
D. `subprocess.run("du -sh " + path, shell=True)`

---

**4. (Short answer)** Explain, in your own words, why `subprocess.run(...,
shell=True)` with an untrusted string argument is a real security
vulnerability rather than just a style preference — what specifically can go
wrong, and why does it matter even for an "internal only" ops script?

---

**5. (Scenario)** An on-call engineer gets paged at 3 a.m. because a nightly
disk-check script exited non-zero. The log shows a full Python traceback
ending in `PermissionError: [Errno 13] Permission denied: '/var/log/secure'`.
What is wrong with this script's error handling, and what should the script
have printed instead? Also: what exit code strategy would let a monitoring
system distinguish "a disk is actually full" from "this script hit a
permissions problem," and why would that distinction matter operationally?

---

**6. (Short answer)** Why does it matter, in an operational script whose
output might be piped into another tool or redirected to a file, whether a
given `print()` statement writes to stdout versus stderr? Give a concrete
example of what breaks if this convention is ignored.
