# Session 3.5 Quiz — Answer Key & Grading Guidance

---

**1. Answer: A**

By default, GitHub Actions jobs run in parallel unless a dependency is declared explicitly with `needs:`. With no `needs:` key on any of the three jobs, `lint`, `test`, and `build` all start the moment the workflow triggers, each on its own freshly provisioned runner. There is no implicit ordering, alphabetical or otherwise (B is false), no requirement to declare `needs:` at all (D is false — it's entirely valid to have unrelated parallel jobs), and nothing skips automatically (C is false — skipping only happens when a job's `needs:` predecessor fails). If a learner picks B, C, or D, it's worth confirming they understand that GitHub Actions' default behavior is parallel-and-independent, and ordering is something you opt into, not something the platform infers from job names or file position.

---

**2. Grading guidance**

A strong answer notes that a YAML pipeline file committed to the repository is versioned with the exact commit it built: checking out `a3f9c2d` from six months ago also gets you `.github/workflows/ci.yml` exactly as it existed at that commit, so the pipeline definition you're reading is *provably* the one that ran, not today's UI configuration applied retroactively. A web-UI-configured pipeline (classic Jenkins job configuration is the canonical example) has no such guarantee — the job's settings live in the CI tool's own database, get edited in place with no required history, and by the time you're debugging an old build, the "pipeline" you can see in the UI reflects whatever it's been edited to look like since, not necessarily what ran against that old commit. Full credit requires the answer to connect versioning specifically to reproducing an *old* build, not just a general "code is better than UI" restatement.

---

**3. Answer: C**

A caller can only pass inputs the reusable workflow has explicitly declared under `on: workflow_call: inputs:`. Passing `environment` when the callee never declared it is a real, immediate failure — GitHub Actions validates this at the point the calling workflow references the reusable one, not something it silently tolerates (A is false), auto-forwards as an environment variable (B is false, and also not how `inputs` work at all), or auto-repairs by rewriting the callee's declaration (D is false — nothing about GitHub Actions ever edits a workflow file for you). This is precisely the bug in this session's hands-on exercise: fixing it requires adding the missing `environment` input declaration to the callee, not just adjusting the caller.

---

**4. Grading guidance**

A strong answer identifies that the actual problem is architectural, not a content problem in any one file: 40 independent, hand-maintained copies of "the same" pipeline will inevitably drift, because every local tweak to fix a one-off problem in one repo has no mechanism to propagate anywhere else, and no single source of truth exists to audit against. The fix is converting the shared "lint → test → build → deploy" shape into a single reusable workflow (`on: workflow_call`) that all 40 repos call via `uses:`, referencing a pinned tag (e.g., `@v1`) of a shared workflows repository. A strong answer explicitly explains why re-copy-pasting a "corrected" version is not a real fix: it resets the drift clock to zero but does nothing to prevent the exact same divergence from recurring the next time any one repo's maintainers make a local edit under time pressure — the structural cause (40 independently editable copies) is untouched. Partial credit if the answer names "reusable workflow" without explaining why re-copying doesn't solve the underlying repeated-drift problem.

---

**5. Grading guidance**

A composite action bundles a sequence of steps into a single reusable step, invoked with a single `uses:` line inside an existing job's `steps:` list — it runs on that job's own runner, alongside whatever other steps are in that job, sharing its filesystem and environment for the job's duration. A reusable workflow bundles one or more entire jobs, invoked with `uses:` at the job level via `workflow_call`, and each job inside it gets its own separate, fresh runner, with its own `needs:`-based ordering if there's more than one.

A strong example for choosing the composite action: standardizing a short, linear sequence of setup commands that need to run *inside* many different jobs that otherwise do very different things — for instance, "check out the repo, set up the language runtime at a pinned version, restore the dependency cache" — where each calling job still wants to run its own distinct steps afterward (one job lints, another builds a Docker image, another runs a security scanner) rather than inheriting an entire fixed multi-job pipeline shape. Full credit requires a concrete scenario, not just the abstract distinction.

---

**6. Grading guidance**

Because `deploy-token` is declared `required: true` in the reusable workflow's `on: workflow_call: secrets:` block, and the caller supplies no `secrets:` key at all, the run fails — GitHub Actions validates that every required secret is supplied by the caller before the reusable workflow actually executes; it does not fall back to an empty value or skip the step that needs it. The caller has two real fixes: explicitly pass the secret, `secrets: deploy-token: ${{ secrets.DEPLOY_TOKEN }}` (naming the caller's own repository secret on the right-hand side, which may have a different name than the reusable workflow's declared secret), or use the shorthand `secrets: inherit` to forward every secret available to the calling workflow automatically. A strong answer notes the trade-off between the two: explicit passing is more auditable and deliberate (you can see exactly which secrets a given call actually uses), while `secrets: inherit` is less typing but forwards everything, which is a broader trust boundary for a shared workflow used by many repos with different secret sets.
