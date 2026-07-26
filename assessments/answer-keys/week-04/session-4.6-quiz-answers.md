# Session 4.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

`python:latest` fails `check_base_image_pinned` because it has no explicit version tag (it resolves to `:latest`, which is exactly the unpinned case that check looks for), and it fails `check_multi_stage` because `Dockerfile.insecure` has only one `FROM` instruction total — there's no separate builder stage, so whatever build tooling ends up in that single stage ships straight to runtime. A is wrong (the `.dockerignore` check passes independently in this scenario, and `HEALTHCHECK` is advisory, not required). C names two real failures in the file but not the ones tied to the `FROM` line specifically. D isn't checked by this script at all.

---

**2. Grading guidance**

A strong answer explains that a mutable tag like `latest` can point at a different image every time it's pushed, so pulling `inference-svc:latest` in staging today and again next week can silently return two different sets of bytes — there's no way to know, six weeks from now, exactly what's actually running or reproduce it. `registry_push.py` enforces Session 4.5's tagging convention directly in code: every push must carry an immutable `MAJOR.MINOR.PATCH` version, so the exact artifact behind any deployed tag is always identifiable and never silently overwritten. The strong answer should connect this to the broader idea that a *moving* environment tag (like `inference-svc:dev`) is fine to have and even useful, as long as it's always backed by an immutable version tag underneath it — which is exactly what the script's `env_tag` field alongside the version tag demonstrates.

Partial credit if the answer only says "latest is bad practice" without explaining the specific reproducibility/traceability failure it causes.

---

**3. Answer: B**

This is the multi-stage build pattern from Session 4.2, applied in this session's Dockerfile: the `builder` stage runs `pip install --prefix=/install`, installing packages into an isolated directory; the runtime stage's `COPY --from=builder` pulls over only that installed-packages directory, not pip itself, not the build cache, not any compiler or build-only tooling that might have been needed to install a package with native extensions. A describes what would happen with a careless `COPY . .` instead — not what this instruction does. C is backwards — installation happens in the builder stage, not here. D is wrong — removing this line would mean the runtime stage has no installed dependencies at all, and the application wouldn't run.

---

**4. Grading guidance**

Nothing technically failed — the build succeeded, the push succeeded, the tag is a valid semver, and the audit log has a clean entry. But the whole point of `dockerfile_checklist.py` is that it's supposed to be the gate that runs *before* any push is attempted, catching an unpinned base image, a missing non-root `USER`, a hardcoded secret, or a collapsed single-stage build before that image reaches anywhere else could pull it. Skipping it doesn't mean this particular image is insecure — it might be fine — but it means the pipeline provided zero actual protection against it *not* being fine. This is exactly the "done technically, misses the point" pattern from Part 3: every individual step worked, but the ordering discipline that was supposed to make security non-optional was never actually wired in, so it depends entirely on someone remembering to run the checklist by hand, which is precisely the failure mode Session 4.3 named for manual, occasional security review.

Full credit requires identifying that the *ordering/gating* is what's missing, not any specific technical defect in the image itself.

---

**5. Grading guidance**

This is a deliberate choice, not a bug. The script explicitly labels checks as `required` or `advisory` and only fails its overall exit code on a required check failing — `check_healthcheck_present` is defined with `required=False`. The reasoning: a missing `HEALTHCHECK` is a real gap (an orchestrator can't distinguish "the process started" from "the process is actually ready to serve traffic," which Session 4.3 and 4.2 both touch on), but it isn't a security vulnerability in the same category as running as root, shipping a hardcoded secret, or an unpinned base image drifting underneath you — it's an operational nicety, not a blast-radius concern. Treating every recommended practice as an equally hard blocker risks the same failure mode this program keeps warning about (Session 1.6's Pro path, Session 3.6's required-checks discussion): too many required gates makes people look for ways around the gate entirely, rather than making the pipeline more trustworthy.

Full credit requires naming that "required vs. advisory" tracks something real (blast-radius/security-severity) rather than being arbitrary, and ideally connects it to the same required-vs-informational tension raised elsewhere in the program.

---

**6. Grading guidance**

A strong answer identifies real trade-offs on both sides rather than declaring one design flatly superior. A single combined script is simpler to invoke (one command instead of two) and has less surface area to wire together, but it collapses the fail-fast benefit: if the checklist step is buried inside a larger script, a failure is harder to isolate, and it becomes easy — accidentally or under pressure — to skip straight to the push logic if someone edits the combined script carelessly. Keeping the checklist and the push as two genuinely separate steps means the ordering is enforced structurally (the push step simply doesn't run if the checklist's exit code is non-zero, mirroring `needs: unit-tests` from Week 3's lab), the checklist can be run and iterated on independently of ever touching the registry, and the failure output for "the Dockerfile has a problem" versus "the push was rejected for a bad tag" stays cleanly separated instead of tangled into one script's output. The answer should land somewhere defensible: for a small pipeline like this lab's, two scripts is a small enough cost to be clearly worth it for the ordering guarantee; for a much larger pipeline, an engineer might even further separate scanning (Session 4.3's real Trivy/Grype tooling) from this lab's lightweight checklist as an additional, separate stage.

Full credit requires naming at least one concrete cost of the combined-script alternative (harder failure isolation, or the ordering becoming implicit rather than structural) rather than just asserting "separate scripts are better practice."
