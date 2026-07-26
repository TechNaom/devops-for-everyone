# Session 3.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

`needs:` is purely a dependency/ordering declaration in GitHub Actions — removing it doesn't invalidate the YAML (A is wrong), doesn't change which jobs are configured as required status checks in branch protection (that's a separate setting, so C is wrong), and doesn't duplicate any job (D is wrong). It simply removes the ordering constraint, so `model-gate` starts as soon as the workflow triggers rather than waiting for `unit-tests` to succeed — both jobs still have to pass for the PR to merge, but they'd now run concurrently, silently abandoning the fail-fast ordering that's the actual design intent.

---

**2. Grading guidance**

A strong answer explains that unit tests are cheap and fast (seconds) compared to the model-validation gate (which has to load a model artifact, run it against a golden dataset, and compute accuracy), so running the cheap check first means a broken pull request fails in seconds instead of minutes, and the more expensive check never runs at all when it would have been moot anyway. This should connect explicitly to Session 3.1's core idea that CI's actual product is fast feedback — a pipeline that makes an engineer wait several minutes to learn about a typo that a two-second lint check would have caught immediately is failing at CI's actual job, even if it's "technically" running both checks correctly.

Partial credit if the answer only says "cheap checks first" without connecting it back to Session 3.1's fast-feedback framing specifically.

---

**3. Answer: B**

The gate is functionally correct — it does fail the build when accuracy drops, and that's a real, enforced check. But this session's "done well vs. done technically" framing is specifically about failure *output*, not just failure *behavior*: a gate that fails with a bare, contextless error forces whoever's debugging it to reproduce the failure locally with added print statements just to learn the accuracy number and which examples failed — exactly the "moves the debugging cost to the worst possible moment" problem Part 3 describes. A is too harsh (it does provide real protection), C ignores the readability requirement entirely, and D isn't a reasonable response to a Vague-output problem — the fix is better output, not removing automation.

---

**4. Grading guidance**

A strong answer says this is *not* a violation of the fail-fast design as built — the fail-fast ordering in this session is specifically about the relationship *between* the two jobs (model-gate waits on unit-tests), not about skipping the model-gate job entirely based on which files changed in a given PR. Since both jobs are configured as required status checks, both are expected to run on every PR by default, including a README-only change; that's a legitimate design choice trading a few minutes of redundant CI time for the simplicity of "the gate always runs, no exceptions to reason about." The strongest answers will also note that a more sophisticated pipeline *could* add path filtering (only run model-gate if `model_gate/` or `service/` files changed) as a further optimization, but that's an enhancement beyond what this lab builds, not a bug in what was built.

Full credit requires recognizing that "always runs" was a deliberate simplicity trade-off, not an oversight, even though a learner may reasonably suggest path filtering as an improvement.

---

**5. Grading guidance**

The argument is wrong specifically in the failure case: "faster when both would have passed anyway" quietly assumes you already know the outcome before running anything, which is exactly the information CI is meant to produce, not assume. When the unit tests *would* have failed, running the (expensive) model-gate job in parallel wastes real compute and CI minutes checking a model against a golden dataset for a PR that was always going to be rejected on the unit-test failure alone — and forces whoever's looking at the PR to open two failing job logs and figure out which one is the "real," causally-first failure versus a downstream symptom. The cost isn't paid when everything passes (the teammate's happy-path scenario); it's paid specifically in the failure case that fail-fast ordering exists to make cheap.

Partial credit if the answer names "wasted compute" without also naming the debugging-clarity cost of two jobs failing at once with no clear causal order.

---

**6. Grading guidance**

A strong answer identifies real trade-offs on both sides rather than declaring one design flatly superior. Combining everything into one job is simpler to read as a single file and has less workflow boilerplate, but it collapses the fail-fast benefit entirely (a lint failure and a model-accuracy failure look identical in the CI UI — one red job, one generic name) and makes the failure output harder to scan (a teammate has to read through a long combined log to find which specific step actually failed). Keeping them as two separate jobs, as this session builds, means each failure notification names the actual broken system by itself, the cheap check can genuinely gate the expensive one via `needs:`, and — connecting to Session 3.1's testing-pyramid framing — it mirrors the general principle that fast, narrow-scope checks should be separated from slow, broad-scope ones so a team's fast-feedback loop doesn't get bottlenecked by its slowest check. The answer should land somewhere defensible: for a small pipeline like this one, two jobs is worth the extra YAML; for a much larger pipeline, an engineer might argue for splitting further (as this session's Pro path suggests) rather than combining.

Full credit requires naming at least one concrete cost of the single-job alternative (unclear failure attribution, or loss of fail-fast gating) rather than just restating "separate jobs are better practice."
