# Session 3.5 Quiz: Pipeline-as-Code

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A workflow declares three jobs — `lint`, `test`, and `build` — with no `needs:` key on any of them. What actually happens when the workflow triggers?

A. `lint`, `test`, and `build` all start at the same time, on three separate runners
B. `lint` runs first automatically, because GitHub Actions always orders jobs alphabetically
C. Only `lint` runs; `test` and `build` are skipped because no dependency was declared
D. The workflow fails to start because a `needs:` key is required on every job

---

**2. (Short answer)** Explain, concretely, why a pipeline defined as a YAML file committed to the repository is easier to reproduce a six-month-old build from than a pipeline configured entirely through a CI tool's web UI.

---

**3. (Multiple choice)** A reusable workflow declares `on: workflow_call: inputs: node-version: ...` but never declares an `environment` input. A calling workflow tries to pass `with: environment: staging`. What happens?

A. GitHub Actions silently ignores the extra input and runs the workflow anyway
B. The `environment` value is automatically forwarded as an environment variable instead
C. The run fails, because a caller cannot pass an input the reusable workflow hasn't declared
D. GitHub Actions automatically adds the missing input declaration on first run

---

**4. (Scenario)** Your organization has 40 microservice repositories, each with its own hand-written, slightly-different `ci.yml` that all attempt the same "lint → test → build → deploy" shape. A production incident traces back to one repo's copy silently skipping a security-scan step that every other repo's copy has. Using this session's ideas, explain what architectural change would prevent this class of incident from recurring, and why copy-pasting a "corrected" version into all 40 repos again is not a real fix.

---

**5. (Short answer)** Explain the difference between a composite action and a reusable workflow, and describe a situation where you'd deliberately choose the composite action over the reusable workflow.

---

**6. (Scenario)** A calling workflow invokes a reusable workflow that declares a `required: true` secret named `deploy-token`. The caller's job block only has `with: environment: production` — no `secrets:` key at all. What happens when this workflow runs, and what are the caller's options for fixing it?

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-03/session-3.5-quiz-answers.md`](../../answer-keys/week-03/session-3.5-quiz-answers.md)*
