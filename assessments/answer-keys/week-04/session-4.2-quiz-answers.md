# Session 4.2 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Docker fingerprints a `COPY` layer by hashing the copied files, so `COPY . .` — copying the entire application, including source that changes on nearly every commit — invalidates that layer's cache constantly. Because cache invalidation cascades forward through the rest of the Dockerfile, the `RUN npm ci` layer immediately after it is forced to re-execute on almost every rebuild too, even when `package.json`/the lockfile didn't actually change. If a learner picks A, check whether they understand that Docker's cache is about the *inputs* to an instruction, not the instruction type itself. C is simply false — Docker never reorders your instructions for you.

---

**2. Grading guidance — look for both parts:**

- **Mechanism:** a Dockerfile with more than one `FROM` statement, where each `FROM` starts a new, independent build stage with its own fresh filesystem (later stages do not automatically inherit anything from earlier ones).
- **The cross-stage instruction:** `COPY --from=<stage-name-or-index>`, which pulls specific files out of an already-built earlier stage into the current one — this is the *only* way artifacts move between stages.

Full credit requires both the multi-`FROM` mechanism and the specific `COPY --from=` instruction named correctly. Partial credit if a learner describes the benefit (smaller final image) accurately but can't name `COPY --from=` specifically.

---

**3. Grading guidance**

A strong answer identifies that Alpine uses **musl libc** instead of Debian/`-slim`'s **glibc**, and a native addon precompiled against glibc is not guaranteed to work against musl — it can fail to load entirely (a missing-symbol error at import/require time, exactly as described) or, in less obvious cases, behave subtly differently at runtime (e.g. differences in musl's `getaddrinfo`/DNS resolution behavior versus glibc's). The myth is that Alpine's real, genuine size advantage is sometimes treated as a universal "always smaller is always better" rule, when in fact the correct choice depends on whether the dependency tree is actually musl-clean. For a dependency tree with native/precompiled components and any doubt about musl compatibility, `-slim` (Debian-based, glibc) is the more honest choice even though it's larger.

Partial credit if a learner correctly identifies "glibc vs. musl incompatibility" without naming which is which, or without connecting it back to precompiled/native dependencies specifically.

---

**4. Answer: B**

Smaller images pull faster in CI/CD pipelines (every pipeline run typically pulls fresh) and at deploy/autoscale time (a slow pull delays how fast a new replica can come up under load); they carry fewer installed packages, which means a smaller set of possible CVEs to track and fewer tools available to an attacker who gets a shell; and in some orchestration contexts (serverless containers, aggressive autoscalers), a smaller image measurably reduces cold-start latency because the runtime has to fetch and unpack the whole image before execution can begin. A is a fabricated constraint. C is wrong — a running, already-warmed container's runtime performance isn't determined by the on-disk image size. D contradicts A/B's actual real-world effects.

---

**5. Grading guidance**

The proposal is **partially correct but incomplete**. Combining the ten `RUN` lines into one does reduce the layer count, but layer count alone isn't where the size savings live — the actual saving comes from combining the *install* with a **cleanup** step (e.g. `rm -rf /var/lib/apt/lists/*`) inside that same, single `RUN`. Because Docker layers are immutable once written, package-manager cache/metadata written by `apt-get update`/`install` in an earlier `RUN` still occupies space in that already-committed layer even if a later, separate `RUN` deletes those files — deleting in a later layer doesn't shrink an earlier one. A strong answer explicitly names this immutable-layer mechanism and states that the fix is `RUN apt-get update && apt-get install -y <packages> && rm -rf /var/lib/apt/lists/*` as a single instruction, not merely "fewer `RUN` lines."

Partial credit if a learner says "combine them" without explaining why immutability of earlier layers is the actual reason cleanup has to happen in the same `RUN`.

---

**6. Grading guidance**

**Build stage:** compilers/transpilers (e.g. `tsc`, a C/C++ toolchain for a native dependency), full `devDependencies` or build-only packages, raw source files, and any build-time caches — none of which the running application needs, only the process of producing it.

**Runtime stage:** the compiled/transpiled output only (a `dist/` folder, a compiled binary, an installed wheel/package), the application's production-only runtime dependencies, and a minimal base image appropriate for what those runtime dependencies actually require (Part 1's `-slim`-vs-Alpine judgment call).

On the security framing: a strong answer explains that leaving build-only tools (a compiler, a package manager capable of installing arbitrary new software, a shell with broad utilities) in the final image isn't just wasted space — it hands an attacker who compromises the running container a ready-made toolkit to build, install, or compile something new on the box they just got into, rather than being limited to whatever the application itself can do. Removing those tools from the runtime image doesn't prevent every attack, but it meaningfully narrows what a successful compromise can be turned into.

Partial credit if the answer correctly separates build-time vs. runtime tools but frames the risk only as "wasted space," without connecting it to what an attacker with shell access in the container could actually use those tools for.
