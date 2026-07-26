# Session 4.2 Quiz: Writing Production-Grade Dockerfiles

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A Dockerfile copies the entire application directory with `COPY . .` and then runs `RUN npm ci` immediately after. What's the main consequence for the build cache?

A. Nothing — `RUN npm ci` always re-executes regardless of what came before it
B. The `npm ci` layer is invalidated on almost every rebuild, because the preceding `COPY . .` layer's cache is busted by any source-code change, and cache invalidation cascades to every later instruction
C. Docker automatically reorders instructions to put dependency installs first, so this has no real effect
D. This only matters for images larger than 1GB

---

**2. (Short answer)** Explain what a multi-stage Dockerfile build actually is — the mechanism, not just the benefit — and name the specific instruction that pulls files from one stage into another.

---

**3. (Scenario)** A team's Node.js service uses a native addon that's precompiled against glibc. An engineer switches the Dockerfile's base image from `node:20-slim` to `node:20-alpine` to shrink the image, and the service now fails at startup with a missing-symbol error. Explain what almost certainly happened and why "Alpine is always smaller, so it's always the better choice" is a myth.

---

**4. (Multiple choice)** Which of the following is the most accurate reason smaller container images matter in production, beyond raw disk usage?

A. Smaller images are required by the Docker Hub free tier
B. Faster pulls in CI/CD and at deploy time, a smaller attack surface from fewer installed packages, and in some platforms, faster cold starts
C. Smaller images automatically run faster once the container is already running and warmed up
D. Image size has no real operational effect; it's purely an aesthetic/cost concern

---

**5. (Scenario)** A Dockerfile has ten separate `RUN apt-get install -y <package>` lines, one per package, with no cleanup step. A junior engineer proposes combining all ten into a single `RUN` command to "reduce layers and save space." Evaluate this proposal: is it correct, and what's missing from it to actually achieve a meaningful size reduction?

---

**6. (Short answer)** Describe, specifically, what belongs in a Dockerfile's build stage versus its final runtime stage for an application with a real compiled/transpiled build step (e.g. TypeScript, or a natively compiled dependency) — and explain, in your own words, why leaving build-only tools in the final image is a security concern, not just a size one.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-04/session-4.2-quiz-answers.md`](../../answer-keys/week-04/session-4.2-quiz-answers.md)*
