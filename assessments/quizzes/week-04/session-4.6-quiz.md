# Session 4.6 Quiz: Week 4 Lab — Mini Build Day

Six questions, mixed format, synthesizing the whole week. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** `dockerfile_checklist.py` flags `Dockerfile.insecure`'s single `FROM python:latest` line as failing two separate required checks at once. Which two?

A. Missing `.dockerignore` and missing `HEALTHCHECK`
B. Unpinned/`latest` base image, and not a multi-stage build (only one `FROM` instruction)
C. Hardcoded secret and missing `USER` instruction
D. Missing `WORKDIR` and missing `EXPOSE`

---

**2. (Short answer)** Explain why `registry_push.py` refuses to push a tag like `latest`, requiring a semantic version instead. Connect your answer to a specific idea from Session 4.5.

---

**3. (Multiple choice)** In the hardened `Dockerfile`, what is the purpose of `COPY --from=builder /install /usr/local` in the runtime stage?

A. It copies the entire build context, including test files, into the final image
B. It copies only the already-installed packages from the builder stage, so pip, the build cache, and any compilers never ship in the runtime image
C. It installs the application's dependencies for the first time, inside the runtime stage
D. It is unnecessary and could be deleted without changing the final image

---

**4. (Scenario)** A teammate runs `docker build` and then immediately runs `registry_push.py push`, without ever running `dockerfile_checklist.py`. The push succeeds and the image reaches the `dev` tag. Using this session's "done well vs. done technically" framing, what's the real problem here, even though nothing technically failed?

---

**5. (Short answer)** `dockerfile_checklist.py` treats a missing `HEALTHCHECK` as "advisory," not "required" — meaning it doesn't fail the checklist's overall exit code. Is this a bug in the script's design, or a deliberate choice? Justify your answer.

---

**6. (Scenario)** Six months after this lab, a new engineer asks why the pipeline needs both a security checklist step AND a separate registry-push step, instead of one script that builds, checks, and pushes all at once. Using ideas from this week (fail-fast ordering, non-root/minimal-base security, and Session 4.5's tagging/promotion discipline), explain the actual trade-off, and which design you'd defend.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-04/session-4.6-quiz-answers.md`](../../answer-keys/week-04/session-4.6-quiz-answers.md)*
