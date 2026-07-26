# Exercise: Containerize an Inference Service — Multi-Stage Build, Security Scan, Registry Push

**Session:** 4.6 — Week 4 Lab: Mini Build Day
**Format:** Live build (Docker installed locally, plus Python 3.11+) — ~45–60 minutes
**Files provided here:** `app/app.py` + `app/requirements.txt` + `app/tests/test_app.py`, `Dockerfile.insecure`, `.dockerignore`, `dockerfile_checklist.py`, `registry_push.py`

---

## Why this exercise

Every prior exercise this week tested one idea in isolation: containers-vs-VMs intuition, a production-grade Dockerfile, a single insecure Dockerfile to harden, a model-artifact packaging pattern, a registry retention policy. Today's build is the synthesis — take a real (if deliberately tiny) inference service, containerize it the way Session 4.2 taught, harden it the way Session 4.3 taught, run a security gate against it before anything ships, and push it to a simulated registry with the tagging and promotion discipline Session 4.5 taught. Nothing here is new information; it's proof that it all connects into one build.

There's no `project/` folder for this session — this build *is* the week's capstone, in the same spirit as Session 3.6's CI-pipeline lab.

## What you're building

1. **A hardened, multi-stage `Dockerfile`** for the inference service in `app/` — you write this one from scratch. There's no finished `Dockerfile` handed to you here; only `Dockerfile.insecure`, which is what you're contrasting against, not what you edit.
2. **A completed `dockerfile_checklist.py`** — two of its checks are left as `TODO`s for you to implement. Once they're done, you'll use this same script to validate both `Dockerfile.insecure` (it should fail loudly) and your own hardened `Dockerfile` (it should pass cleanly).
3. **A completed `registry_push.py`** — one function, `compute_digest`, is left as a `TODO`. Once it's implemented, you'll use the script to push your image with proper semantic-version tagging, watch it reject a `latest` tag on purpose, and promote it from `dev` to `staging` without a rebuild.

## The tasks

### Task 1 — Run the service's tests first

Before touching Docker at all, confirm the service itself works:

```
cd app
pip install -r requirements.txt
pip install pytest
pytest tests -q
```

All six tests should pass. A Dockerfile around a service that doesn't already work correctly on its own just containerizes the bug — don't move on until this is green.

### Task 2 — Implement the two checklist TODOs

Open `dockerfile_checklist.py`. Two functions are unimplemented and will raise `NotImplementedError` if called:

1. `check_base_image_pinned` — flag any `FROM` image that has no tag at all, or is explicitly tagged `latest`.
2. `check_no_hardcoded_secrets` — flag any `ENV`/`ARG` instruction that assigns a secret-shaped key (`API_KEY`, `PASSWORD`, `TOKEN`, etc.) a non-placeholder value.

Full instructions for both are in the `TODO` comment blocks directly above each function — read them closely, they specify the exact return shape expected. Once both are implemented, run:

```
python dockerfile_checklist.py Dockerfile.insecure
```

You should see at least four `REQUIRED` checks fail: unpinned base image, single-stage build, no non-root `USER`, and a hardcoded `API_KEY`. If your two TODOs are implemented correctly, the unpinned-base and hardcoded-secret failures should be among them, with a clear, specific detail message for each — not a stack trace.

### Task 3 — Write the hardened Dockerfile

Now write your own `Dockerfile` (a new file — don't edit `Dockerfile.insecure`) that containerizes `app/app.py` correctly, applying everything from Sessions 4.2 and 4.3:

- A **multi-stage build**: a `builder` stage that installs `app/requirements.txt`, and a separate `runtime` stage that copies over only the installed packages and the application code — no compiler, no pip cache.
- A **pinned base image** (not `latest`) in both stages.
- A **dedicated, non-root user**, created before `USER` switches to it, with that `USER` instruction coming after any root-only setup and before the app starts.
- A `HEALTHCHECK` hitting the service's `/healthz` route (recommended, though the checklist only treats it as advisory).
- No secrets baked into `ENV`/`ARG`.

Validate it against your own completed checklist:

```
python dockerfile_checklist.py Dockerfile
```

Don't move on until every `REQUIRED` line prints `PASS`. Then actually build and run it:

```
docker build -t inference-svc:1.0.0 -f Dockerfile .
docker run --rm inference-svc:1.0.0 whoami        # should NOT print root
docker run -d -p 8080:8080 --name inference-svc inference-svc:1.0.0
curl -s http://localhost:8080/healthz
curl -s -X POST http://localhost:8080/predict -H "Content-Type: application/json" -d "{\"text\": \"this is a great day\"}"
docker stop inference-svc
```

### Task 4 — Implement `compute_digest`, then push

Open `registry_push.py`. One function, `compute_digest`, is unimplemented. The `TODO` block above it specifies exactly what it needs to do: walk a directory, skip a short list of noise directories/files, and hash every remaining file's relative path plus contents, in a stable sorted order, into one `sha256:`-prefixed digest string.

Once it's implemented:

```
python registry_push.py push --service inference-svc --version 1.0.0 --env dev --context app
```

This should print a `PUSHED` line with a digest and confirm it recorded an entry in `registry_log.jsonl`. Now try to push with a bad tag on purpose:

```
python registry_push.py push --service inference-svc --version latest --env dev --context app
```

This should be `REJECTED`, with an explanation — not silently accepted. If it's accepted, your `compute_digest` may be fine but something about the semver check has been broken; re-read `cmd_push`.

### Task 5 — Promote without rebuilding, then check retention

```
python registry_push.py promote --service inference-svc --version 1.0.0 --from-env dev --to-env staging
python registry_push.py list --service inference-svc --keep 3
```

Confirm the promoted entry's digest is identical to the pushed entry's digest — promotion should never recompute or change it. Push two or three more versions (`1.0.1`, `1.1.0`, etc. — you can just bump `--version` without changing any files) and re-run `list` with `--keep 2` to see the retention rule mark older versions `PRUNE`.

## Debug the Reasoning

Suppose someone on your team runs `docker build` and `registry_push.py push` back-to-back, in a script, without ever calling `dockerfile_checklist.py` in between. The push succeeds, the tag is valid semver, nothing crashes. Using this session's "done well vs. done technically" framing: what's actually missing here, even though nothing technically failed? (Hint: it isn't about whether *this particular* image happens to be secure.)

## What "done" looks like

- `pytest app/tests -q` passes, unmodified, before you touch Docker.
- `dockerfile_checklist.py`'s two TODOs are implemented, and running it against `Dockerfile.insecure` produces at least four specific, readable `REQUIRED` failures.
- Your own `Dockerfile` is a genuine multi-stage build, runs as a non-root user, is pinned to a specific base-image tag, and passes every `REQUIRED` check in your completed checklist.
- The image actually builds and runs, and `/healthz` and `/predict` both respond correctly over a real `docker run`.
- `registry_push.py`'s `compute_digest` is implemented, a `1.0.0` push succeeds, a `latest` push is rejected, a promotion preserves the exact same digest, and `list` correctly marks old versions for pruning under a retention limit.

## Checking your work

Compare your hardened `Dockerfile` and your completed `dockerfile_checklist.py` / `registry_push.py` against the worked reference in [`codebase/solutions/week-04/session-4.6/`](../../../solutions/week-04/session-4.6/), which includes the finished versions of all three plus the original `Dockerfile.insecure` and the same `app/` service, run and verified.

## Pro path

See this session's Pro path challenge in the chapter itself: add one genuinely useful additional `REQUIRED` check of your own design to `dockerfile_checklist.py` — for instance, flagging an indiscriminate `COPY . .` instead of copying specific files — and write a short paragraph arguing where the line is between a check that should block a push and one that should stay advisory-only.
