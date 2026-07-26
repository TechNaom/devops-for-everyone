# Exercise: Rewrite a Bloated Dockerfile

**Session:** 4.2 — Writing Production-Grade Dockerfiles
**Format:** Hands-on, real Docker build — ~20–25 minutes
**Files:** `Dockerfile` (the naive "before"), `app/` (the TypeScript service, correct — don't edit it)

---

## The service

`app/` is a tiny, real TypeScript HTTP service (`express`, one `/status` route). It has a genuine build step: `npm run build` runs `tsc`, compiling `app/src/index.ts` into `app/dist/index.js`. That build step is exactly what makes this a legitimate multi-stage-build candidate, not a toy example.

## The task

1. Build the naive Dockerfile as given, and confirm it works:
   ```
   docker build -t hello-status:naive .
   docker run --rm -p 3000:3000 hello-status:naive
   curl http://localhost:3000/status
   ```
2. Check its size: `docker images hello-status:naive`. Note it down.
3. Rewrite `Dockerfile` from scratch as a proper **multi-stage build**, applying everything from the lesson:
   - A `builder` stage that installs *all* dependencies (including `devDependencies`) and runs `npm run build`.
   - A final runtime stage, starting fresh from a minimal base image, that installs **only** production dependencies and copies in just the compiled `dist/` output via `COPY --from=builder`.
   - Correct instruction ordering — dependency manifests copied and installed before application source, so a source-only change doesn't force a full reinstall.
   - A `.dockerignore` file, so `node_modules/` (if present on your host) and other unneeded files never enter the build context at all.
   - Justify, in a comment or a short note, your base-image choice (Alpine vs. `-slim`) using the glibc/musl reasoning from Part 1 — this app has no native dependencies, so make the call and say why it's safe here.
4. Build your rewritten version and compare:
   ```
   docker build -t hello-status:multistage .
   docker images | grep hello-status
   ```
   Confirm it still serves `/status` correctly, then compare the two sizes directly.

## What "done" looks like

- Both images build and correctly serve `GET /status`.
- The multi-stage image is meaningfully smaller than the naive one (expect roughly a 5–8x reduction working from the same base family).
- Your final image contains no TypeScript compiler, no `devDependencies`, and no raw `.ts` source — you should be able to justify this by describing what `COPY --from=builder` actually pulled across and what it deliberately left behind.
- You can explain, specifically, why the naive Dockerfile's instruction order was a caching mistake, not just a style preference.

## Checking your work

Compare your rewritten Dockerfile against [`codebase/solutions/week-04/session-4.2/`](../../../solutions/week-04/session-4.2/) once you've made a genuine attempt. Your exact syntax may differ slightly (stage names, exact base-image tag) — what matters is whether the same three disciplines from the lesson (instruction ordering, multi-stage separation, minimal final base) are all actually present.

## Pro path

If you want the harder version of this exercise — a Python service with a dependency that requires compiling native code against a system library, where the build-stage-vs-runtime-stage line is genuinely harder to draw — see this session's project: [`chapters/session-4-2-writing-production-grade-dockerfiles/project/`](../../../../chapters/session-4-2-writing-production-grade-dockerfiles/project/).
