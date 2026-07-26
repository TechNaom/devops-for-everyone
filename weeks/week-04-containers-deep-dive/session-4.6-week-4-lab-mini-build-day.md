# Session 4.6: Week 4 Lab — Mini Build Day

**Week:** 4 — Containers Deep Dive
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, you've built a real mental model of containers: why they exist at all and what they actually are underneath the marketing (Session 4.1's namespaces and cgroups, not a lightweight VM), how to write a Dockerfile that's genuinely production-grade instead of merely working (Session 4.2's multi-stage builds and layer-caching discipline), why a container's shared kernel makes security a small number of load-bearing decisions rather than a bolt-on checklist (Session 4.3's non-root users, minimal base images, and CI-gated scanning), what changes once a multi-gigabyte model artifact is the payload instead of a few megabytes of application code (Session 4.4), and how an image actually becomes something a staging host, a production cluster, and a teammate's laptop can all pull the same trustworthy bytes from (Session 4.5's tagging, promotion, and retention discipline). Today, none of that is new information. Today is about proving to yourself that it connects, by containerizing one small, real inference service the way an actual AI-platform team would: a hardened multi-stage build, a security check that runs before anything ships, and a registry push that refuses to let sloppy tagging discipline slide through.

This is the same instinct Session 3.6 built at the end of Week 3, aimed at a different layer of the stack. There, the discipline was "a fast check gates a slower one, and nothing merges unless both are green." Here, the discipline is the same shape, one level down: a security scan gates a registry push, and nothing gets promoted toward production unless the scan actually passed. If you can already explain why `model-gate` needed `needs: unit-tests` in Week 3, you already have the reasoning you need for why `dockerfile_checklist.py` needs to run, and pass, before `registry_push.py` ever gets invoked.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build has exactly four pieces, and each one exists because of a specific failure mode from earlier this week.

**1. A tiny, honest stub of an inference service.** `app/app.py` is a Flask service with two routes: `GET /healthz`, a liveness check, and `POST /predict`, which takes `{"text": "..."}` and returns a canned, keyword-based `{"label", "confidence", "model_version"}` response. It is deliberately not a real model — the point of this lab is the container around the service, not the service itself — but it has real, testable behavior: it validates its input and returns `400` on a missing or blank `text` field instead of crashing or guessing. `app/tests/test_app.py` exercises exactly those cases, including the boundary that a naive implementation gets wrong: a request with only whitespace in `text` should be rejected the same as an empty string.

**2. A hardened, multi-stage `Dockerfile`, built directly on Session 4.2 and 4.3.** A `builder` stage installs dependencies with pip; a separate `runtime` stage copies over only the installed packages and the application code — no compiler, no pip cache, nothing used to *build* the image ships in what actually *runs*. The runtime stage creates a dedicated `appuser` and switches to it with `USER appuser` before the app ever starts, pins its base image to `python:3.11.9-slim` (not `latest`), and ships a `HEALTHCHECK` so an orchestrator can tell "the process started" apart from "the process is actually serving traffic."

**3. A security checklist script that's a required gate, not a suggestion.** `dockerfile_checklist.py` is a small, dependency-free scanner — not a real CVE database like Trivy or Grype (Session 4.3 covers those), but a fast, offline check for the specific red flags that session named as the ones that actually bite teams: an unpinned or `:latest` base image, a single-stage build, a Dockerfile that never drops root, secret-shaped values hardcoded into `ENV`/`ARG`, and a missing `.dockerignore`. It exits non-zero if any *required* check fails, and prints an advisory (non-blocking) note if the recommended `HEALTHCHECK` is missing. `Dockerfile.insecure` exists purely as something for this script to fail loudly against — an unpinned `python:latest` base, a hardcoded `API_KEY`, no multi-stage split, no `USER` — literally never meant to be built.

**4. A simulated registry push with real tagging and promotion discipline.** `registry_push.py` has no real registry account and makes no real network call — the point is the discipline from Session 4.5, not the transport. It computes a stable, content-addressed digest for the build context, refuses to accept anything but a semantic-version tag (rejecting `latest` outright, with an explanation of why), records every push and promotion as a JSON line in a local audit log, and applies a keep-newest-N retention rule when listing a service's history.

<div class="diagram">
Pipeline shape (security gate first, registry push second)

Build the image
   │
   ▼
┌───────────────────────────┐
│  dockerfile_checklist.py   │   fast, offline: pinned base, multi-stage,
│  (REQUIRED checks)         │   non-root USER, no baked-in secrets,
└──────────┬──────────────────   .dockerignore present. Any REQUIRED
           │  exit 0 required     check failing exits non-zero.
           ▼
┌───────────────────────────┐
│  registry_push.py push     │   only runs once the checklist passed.
│  (semver tag, digest,      │   Rejects a non-semver tag outright,
│   audit log entry)         │   logs the push, moves the env tag.
└──────────┬──────────────────
           │
           ▼
   registry_push.py promote  →  same digest, new env, no rebuild
</div>

Notice what this deliberately does *not* do: it doesn't push first and scan afterward "to save a step." A push that happens before the security gate runs is a push an insecure image can slip through unnoticed — the entire point of today's ordering is that the cheap, fast, offline check runs first, and a registry push is the reward for passing it, not a parallel activity.

---

## Part 2: The Build, Step by Step

**Step 1 — Start from the service, not the Dockerfile.** `app/app.py` and `app/requirements.txt` (just `flask==3.0.3`) exist first, and `app/tests/test_app.py` proves the service behaves correctly *before* anything gets containerized. Run `pytest app/tests -q` locally — six tests, all passing — before touching Docker at all. A Dockerfile around a service that doesn't already work correctly on its own just containerizes the bug.

**Step 2 — Write the hardened Dockerfile as two stages.**

```dockerfile
# ---- build stage ----------------------------------------------------
FROM python:3.11.9-slim AS builder
WORKDIR /build
COPY app/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- runtime stage ----------------------------------------------------
FROM python:3.11.9-slim AS runtime
RUN groupadd --gid 1000 appuser \
    && useradd --uid 1000 --gid appuser --shell /usr/sbin/nologin --no-create-home appuser
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app/app.py .
USER appuser
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/healthz')" || exit 1
CMD ["python", "app.py"]
```

Every line here traces back to a specific earlier session: `AS builder`/`AS runtime` and `COPY --from=builder` are Session 4.2's multi-stage pattern; `groupadd`/`useradd`/`USER appuser` is Session 4.3's non-root rule; the pinned `python:3.11.9-slim` tag (never `latest`) is Session 4.3's minimal-base and pinned-version discipline at once; the `HEALTHCHECK` is the same orchestrator-readiness concern Session 4.3 flagged as advisory-but-recommended.

**Step 3 — Run the checklist against the hardened Dockerfile, then against the deliberately broken one.** `python dockerfile_checklist.py Dockerfile` prints six checks, all `PASS`, and exits `0`. `python dockerfile_checklist.py Dockerfile.insecure` prints four `REQUIRED` checks failing — unpinned base, single-stage, no non-root user, a hardcoded `API_KEY` — plus a missing `.dockerignore` in that scenario, and exits `1`. This is the exact gate a real CI pipeline would run before allowing a build to proceed toward a registry: the same fail-fast idea from Week 3, just checking Dockerfile hygiene instead of test results.

**Step 4 — Only now, push.** `python registry_push.py push --service inference-svc --version 1.0.0 --env dev --context app` computes a digest, records a JSON audit-log entry, and repoints the `inference-svc:dev` tag. Try it with `--version latest` instead, and the script refuses outright, printing exactly why: an immutable version tag is the only thing that lets anyone answer "what's actually running six weeks from now" — Session 4.5's tagging convention, enforced in code instead of left as a policy document nobody reads.

**Step 5 — Promote without rebuilding.** `python registry_push.py promote --service inference-svc --version 1.0.0 --from-env dev --to-env staging` looks up the exact digest that was pushed to `dev`, and moves the `staging` tag to point at that same digest — never re-hashing, never rebuilding. This is Session 4.5's "build once, promote the same artifact" principle made literal: the bytes that get promoted are provably the same bytes that were already validated downstream.

**Step 6 — List and prove retention.** `python registry_push.py list --service inference-svc --keep 3` prints every current moving tag (`dev`, `staging`) and marks each immutable version tag `KEEP` or `PRUNE` against a keep-newest-N rule — the same retention-policy shape Session 4.5 covered, just applied to this lab's own audit log.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to containerize this service and technically satisfy every requirement in this lab while still building something that fails a teammate the first time it actually matters.

**Done technically (passes, but misses the point):** The image builds, and it happens to run as a non-root user, and it happens to have a `HEALTHCHECK` — but nobody ever wired `dockerfile_checklist.py` into anything that runs automatically. It sits in the repo as a script someone can run "if they remember to," the exact failure mode Session 4.3 named for manual, occasional security review. A push then happens straight after `docker build`, with no gate between them — so the one time someone's Dockerfile drifts (a teammate copies from `Dockerfile.insecure` by accident, or reintroduces a hardcoded key while debugging), nothing stops that image from reaching a registry other environments will pull from.

**Done well (the actual goal):** `dockerfile_checklist.py` runs as a required step immediately after every build, before any push is attempted, and its exit code is what actually gates whether `registry_push.py` gets invoked at all — the same `needs:`-style dependency from Week 3's lab, just expressed as "don't run step 2 unless step 1 exited 0" instead of a GitHub Actions `needs:` field. `registry_push.py` itself refuses a non-semver tag unconditionally, so "someone forgot to version it properly" isn't a failure mode that can even occur — it's rejected at the point of the push, not caught later during an incident. And every push and promotion lands in an append-only audit log, so "what's actually running in staging right now, and where did it come from" is a `grep` away, not a Slack thread of someone trying to remember.

The gap between these two versions isn't more code — the same four files exist either way. It's whether the ordering between them is enforced mechanically or left as something a person has to remember under deadline pressure, which is exactly the moment it reliably won't happen.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before moving into Week 5, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why `dockerfile_checklist.py` needs to run and pass *before* `registry_push.py` is ever invoked — not just that it "should," but the specific failure it prevents if the order is reversed? If the reasoning feels shaky, Session 4.3's "scanning belongs in CI as a gate, not a manual step" framing is worth a second pass.
- When `registry_push.py` rejected a `latest`-tagged push, did the explanation it printed actually make sense to you as a real production risk, or did it feel like an arbitrary rule the script happens to enforce? That gap is exactly Session 4.5's tagging-convention argument, and it's worth rereading if it still feels arbitrary.
- Was there a moment building or reading the multi-stage `Dockerfile` where the reason for `COPY --from=builder` clicked concretely — "oh, that's *why* the compiler and pip cache never end up in the image that ships" — versus a moment it still felt like syntax you're copying without fully owning the reasoning?

This isn't busywork. The single best predictor of struggling with Kubernetes scheduling and deployment (Week 5) is carrying forward a shaky mental model of what's actually inside the image you're about to hand to an orchestrator — because every later session assumes you already trust, and can explain, exactly what a hardened, scanned, properly-tagged image represents.

---

## Points to Remember

- **A security gate that isn't wired into the pipeline is a suggestion, not a gate.** `dockerfile_checklist.py` only does its job if something refuses to let a push happen when it exits non-zero — the script existing in the repo is not the same thing as the discipline being enforced.
- **Multi-stage builds and non-root users are Session 4.2 and 4.3's rules, applied together, not traded off against each other.** A hardened image needs both: nothing used to *build* the image ships in what *runs*, and what runs never runs as root.
- **A registry push is not a network call to simulate — it's a set of rules about tags and history.** Refusing a mutable `latest`-only tag and recording every push/promotion in an auditable log is the actual discipline Session 4.5 was building toward; the transport is the least interesting part.
- **Promotion moves a tag, it never rebuilds an image.** The same digest that was validated in `dev` is the exact same digest that reaches `staging` — that's what makes "the thing we tested is the thing we shipped" a provable fact instead of an assumption.
- **This build reuses every earlier session's rules as one connected system, not five separate facts.** Namespaces/cgroups explain what you're isolating; multi-stage and non-root explain what you're hardening; scanning explains what you're gating; tagging and promotion explain what you're shipping.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-04/session-4.6-quiz.md`](../../assessments/quizzes/week-04/session-4.6-quiz.md) · Answer key: [`assessments/answer-keys/week-04/session-4.6-quiz-answers.md`](../../assessments/answer-keys/week-04/session-4.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through why a Dockerfile security check should gate a registry push, rather than running in parallel with it or after it."*
2. *"A teammate says their image is 'production ready' because it builds and runs correctly. What would you want to verify before agreeing?"*
3. *"Design, at a high level, the ordering of checks you'd want between 'a Dockerfile exists' and 'an image is running in production.' What's required, what's advisory, and why?"*
4. *"A registry push script refuses to accept a `latest` tag. Is that too strict, correctly strict, or not strict enough — and what would change your answer?"*
5. *"How would you explain, to someone who's only worked with VMs, why a shared kernel changes what 'non-root' and 'minimal base image' actually buy you?"*

The full Week 4 written exam, covering all six sessions, is in [`assessments/written-exams/week-04-exam.md`](../../assessments/written-exams/week-04-exam.md).

---

## Core path — guided activity

Build the full pipeline described in Part 1: the inference service and its tests, the hardened multi-stage Dockerfile, the security checklist run against both the hardened and insecure Dockerfiles, and a simulated registry push-then-promote sequence — then confirm the checklist genuinely blocks a push when it fails, and that a non-semver tag is rejected outright. Full starter structure: [`codebase/exercises/week-04/session-4.6/`](../../codebase/exercises/week-04/session-4.6/).

## Pro path — extended challenge

Extend `dockerfile_checklist.py` with one additional, genuinely useful required check of your own design — for instance, flagging a `COPY . .` that would pull in the entire build context indiscriminately instead of copying specific files, or flagging a missing `WORKDIR` before the first `COPY`. Then write a short paragraph, from an architect's seat, on how you'd decide which future checks earn "required, blocks a push" status in a real team's version of this script, versus which stay advisory-only — the same required-vs-informational line Session 1.6 and Session 3.6 both raised, now applied one layer lower, at the image itself.

## What's next

**Week 5: Kubernetes Fundamentals** begins next. The image you just built, scanned, and pushed with real tagging discipline is exactly the kind of artifact Week 5 assumes you already trust completely — because the next five sessions are about handing that image to an orchestrator and trusting it to schedule, restart, and network it correctly, without ever having to re-ask "wait, what's actually inside this thing?"
