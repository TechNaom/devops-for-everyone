# Session 2.3 Quiz: Shell Scripting for Automation

Six questions, mixed format. Answer from memory first, then check against
[`session-2.3-quiz-answers.md`](../../answer-keys/week-02/session-2.3-quiz-answers.md).

---

**1. (Multiple choice)** Which flag in `set -euo pipefail` specifically causes the shell to exit if a variable that was never assigned a value is referenced?

A. `-e`
B. `-u`
C. `-o pipefail`
D. `-x`

---

**2. (Short answer)** Without `set -o pipefail`, what exit status does a pipeline like `curl -sf http://example.com | tee -a out.log` report if `curl` fails but `tee` succeeds? Explain why that's misleading.

---

**3. (Scenario)** A script contains the line `rm -rf $BUILD_DIR/*` where `$BUILD_DIR` is meant to hold a path like `/srv/builds/myapp`. One day it's invoked in an environment where `$BUILD_DIR` is unset. What actually happens when this line runs, and which specific `set` flag would have prevented it?

---

**4. (Multiple choice)** Which of the following best describes what makes a provisioning script idempotent?

A. It runs faster on the second execution than the first
B. It produces the same end state whether run once or multiple times with the same inputs
C. It uses `set -euo pipefail` at the top
D. It never writes to disk

---

**5. (Short answer)** Explain what `trap cleanup EXIT` does, and name one specific scenario where a script without it would leave the filesystem in a worse state than one that has it.

---

**6. (Scenario)** You're reviewing a teammate's deployment script. It has `set -euo pipefail` at the top and every variable is quoted, but it unconditionally does `mkdir "$RELEASE_DIR"` and unconditionally overwrites `"$RELEASE_DIR/config.env"` on every run. A CI retry after a network blip just corrupted a config file a teammate had manually patched as a hotfix. What's missing from this script, and how would you fix it?

---

*Full answer key with model answers: [`assessments/answer-keys/week-02/session-2.3-quiz-answers.md`](../../answer-keys/week-02/session-2.3-quiz-answers.md)*
