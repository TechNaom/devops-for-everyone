# Session 4.4: Packaging Large Model Artifacts

**Week:** 4 — Containers Deep Dive
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 4.1 through 4.3 gave you the standard container-packaging discipline: multi-stage builds, layer caching, minimal base images, non-root users. That discipline was designed against a specific mental model — an application image measured in tens or a few hundred megabytes, where "small and fast" is achievable by trimming dependencies and squashing layers. Model artifacts break that mental model outright. A single set of model weights can be several gigabytes — sometimes tens of gigabytes — which is not a bigger version of the same problem, it's a different problem, and treating it like the same problem is how teams end up with ten-minute image builds, registries quietly filling up with redundant gigabytes, and a "just bake it into the image" instinct that works fine in a five-minute demo and becomes an operational liability in production. This chapter is about recognizing that shift and building the packaging pattern that actually fits it.

---

## Part 1: Why Model Artifacts Break the Normal Container Story

A typical application container image — a Python service, a Node API, a Go binary — is built from a base OS layer plus your application code and its dependencies. Even a fairly "heavy" application image, with a full language runtime and a pile of libraries, usually lands somewhere in the tens to low hundreds of megabytes. Docker's layer-caching model was designed around images at that scale: layers are content-addressed, unchanged layers are reused across builds and pulls, and a registry storing many versions of an image is storing mostly *the same bytes* over and over, deduplicated by layer.

Model weights don't fit that shape at all. A modest fine-tuned model can be a few hundred megabytes; a modern language or vision model routinely runs into single- or double-digit gigabytes. Baking that directly into an image layer produces four compounding problems, not one:

**Slow builds.** Every `docker build` that touches (or invalidates the cache above) a layer containing multi-gigabyte weights has to write those gigabytes to disk as part of the build, even if the weights themselves didn't change. A build that would otherwise take under a minute now takes minutes, purely moving bytes around.

**Slow pulls.** Every node, every CI runner, every developer laptop that pulls the image has to pull however many gigabytes of weights are baked in, every time the image tag changes — even if the only thing that changed was a one-line application fix. A rollback, a routine dependency bump, a config change: all of them now cost a multi-gigabyte pull before the container can even start.

**Wasted registry storage.** Registries deduplicate identical layers across image versions, but only if the layer's *content* is byte-identical. If the weights layer sits above (or is combined with) layers that change on every build — which is extremely easy to do by accident with a naive Dockerfile — the registry ends up storing a full new copy of the same multi-gigabyte weights for every image version, because from the registry's point of view, a layer with even one changed byte is a completely new layer. Multiply a few GB by dozens of image versions over a project's lifetime and the storage bill (and the noise in a retention/cleanup policy) becomes real money and real operational toil, not an abstraction.

**Painful CI/CD cycle times.** CI pipelines build and often push images on every commit. If every pipeline run rebuilds and re-pushes multi-gigabyte weights that haven't changed, your CI minutes, network egress, and feedback-loop latency all scale with model size instead of with code-change size — exactly backwards from what a fast CI/CD loop is supposed to give you (Week 3 covered why fast feedback is the actual point of CI; this is a concrete way model artifacts threaten it).

None of these problems are really about Docker being "bad" at big files — they're about a packaging format designed around the assumption that what you're shipping changes roughly in proportion to your source code, applied to an artifact that's enormous, slow-changing, and *conceptually separate* from your source code. The fix follows directly from naming that mismatch correctly.

---

## Part 2: The Core Pattern — Separate the Weights from the Image

The pattern that actually fits this problem: **don't bake large model weights into the image layer at all.** Keep the container image itself small — the runtime, the application code, the inference server, the dependencies — and have the weights live and version *separately*, in object storage (something like an S3-compatible bucket), a dedicated model registry, or a persistent volume that's mounted into the container at runtime. The image becomes a stable, fast-building, fast-pulling artifact that changes when your code changes. The weights become their own artifact, versioned and stored independently, that changes when your model changes — and those two things change on genuinely different schedules and for genuinely different reasons, so decoupling them is the honest representation of reality, not just an optimization.

Concretely, this usually looks like one of two mechanisms:

- **Download at startup.** The container's entrypoint (or an init container, covered in Part 4) fetches the weights from object storage or a model registry into a local path before the main process starts serving traffic.
- **Mount a volume.** The weights already live on a persistent volume or a shared filesystem, and the container mounts that volume at a known path — no download at all, just attaching to storage that already has the bytes.

### The trade-off this introduces, honestly

This isn't a free win — it's a real trade-off, and it's worth stating plainly rather than glossing over. **Startup now requires a download or mount step**, which means added cold-start latency: a container that used to be "pull image, start process, ready" is now "pull image, start process, fetch or attach weights, *then* ready." For a large model, that download step can itself take minutes, and if your platform scales this service up and down frequently (autoscaling under load, spot-instance churn, frequent redeploys), that cold-start cost is paid repeatedly, not once.

In exchange, you get images that are dramatically smaller, build in a fraction of the time, pull in a fraction of the time, and are genuinely cacheable across versions — a code-only change produces a code-only-sized image diff, not a multi-gigabyte one. For most production AI-serving systems, that trade is worth making deliberately: you mitigate the added startup cost with techniques like pre-warming instances, keeping a warm pool of already-initialized replicas, or caching downloaded weights on the node/volume so a re-scheduled pod doesn't re-download identical bytes (the Pro-path project for this session builds exactly that caching behavior). But it is a trade, not a strictly-better option — a system that genuinely cannot tolerate any added cold-start latency, or that runs in an environment with no reliable access to external storage at container-start time, has a real reason to consider the alternative in Part 3.

---

## Part 3: When Weights Must Ship In the Image

Some deployment contexts genuinely don't have the option of downloading or mounting at startup — an air-gapped environment with no network access out of the cluster, an edge device with no reliable connectivity, or a platform where the extra startup round-trip to object storage is unacceptable for the specific workload. In those cases, the weights do need to travel inside the image, and the discipline shifts from "avoid this" to "do it as carefully as possible."

**Use a dedicated, rarely-changing layer for weights, and nothing else.** Docker layers are cached and reused when their content is unchanged and their position in the Dockerfile is unchanged relative to what invalidates them. If you structure a Dockerfile so the weights are copied in their own `COPY` instruction, isolated from anything that changes on every build (application code, dependency lists, config), then an application-code change invalidates only the layers *after* the weights layer — the weights layer itself is still reused from cache, and isn't re-uploaded to the registry on every push, because its content and its layer digest haven't changed. Get the ordering wrong — say, copying application code *before* the weights, or combining both into a single `COPY . .` — and you silently force a full weights re-layer (and re-push) on every single code change, which defeats the entire point.

**Be deliberate about compression and format.** Model weight files are already largely high-entropy binary data (floating-point tensors), which compresses far less effectively than typical source code or text — so a Dockerfile step that re-compresses an already-dense format may buy little and cost real build time. What actually matters here is choosing a storage/serialization format for the weights themselves that's appropriate for the serving framework you're using and avoiding needless duplication — e.g., not shipping both a training checkpoint format and a separately converted inference format in the same image if only one is ever loaded at serve time.

The honest summary of Part 3: shipping weights inside the image is sometimes the right call given real operational constraints, but it should be a deliberate exception you can justify, with the layer discipline above applied carefully — not the default because "it was easier to just `COPY` everything."

---

## Part 4: The Startup-Time Download Pattern, Correctly

When you do separate weights from the image (Part 2's recommended default), the download step needs to be a *correct, verified* process, not just "curl the file and hope." Two things make this different from a routine dependency download: the files are large enough that a partial or corrupted download is a real, common occurrence rather than a rare edge case, and a corrupted model silently loaded into a serving process can produce plausible-looking but wrong output instead of an obvious crash — arguably worse than the container just failing to start.

The standard shape of this pattern:

1. **An init step runs before the main process.** This can be a dedicated init container (in a Kubernetes pod, an init container runs to completion before any application containers start — a natural fit for "fetch the weights, then let the real workload begin") or a startup script inside the same container that runs before it execs into the actual serving process. Either way, the main application never starts serving traffic until this step has succeeded.
2. **Download the artifact to a known local path**, from object storage or a model registry, ideally into a location backed by a volume that can persist across restarts (so a restart of the same node doesn't necessarily require a full re-download — more on this in the project).
3. **Verify a checksum against a known-good value** (published alongside the artifact when it was uploaded — a SHA-256 digest is the common choice) before treating the download as complete. Multi-gigabyte downloads fail partway through far more often than small ones: network interruptions, timeouts, and storage-quota hiccups all become more likely the longer a transfer takes, and a truncated or partially-overwritten file is easy to end up with silently if you don't check.
4. **On a checksum mismatch, retry** (with a bounded number of attempts and a backoff) rather than proceeding — and if retries are exhausted, fail the init step loudly rather than letting a corrupted artifact reach the serving process. A loud failure here is exactly analogous to the "clean failure" concept from Session 2.5's GPU chapter: it's the good outcome, because someone notices immediately, instead of a corrupted model quietly producing wrong answers in production.

This session's exercise has you build exactly this: a startup script that simulates downloading a model artifact (using a local file copy with a deliberate delay in place of a real network call, so the exercise runs fast and free, with no real infrastructure required), verifies its checksum, and retries on a mismatch — with the checksum-mismatch handling and retry logic left as the parts you implement.

---

## A Worked Example: Baking In vs. Downloading at Startup

Picture a small, deliberately toy "model-serving" scenario: an application container that serves predictions using a "model" that's really just a moderately sized dummy binary file — say, 500 MB, standing in for what would be a multi-gigabyte real model, scaled down so the comparison is fast and free to actually run and reason about, not so large that experimenting with it costs real time or money.

**Approach A — bake the weights into the image.** The Dockerfile copies the application code and the 500 MB dummy weights file into the same image. Every `docker build` that touches this image has to write that 500 MB into a layer; every pull of a new version has to transfer it again unless the weights layer is perfectly cache-stable across builds (achievable, per Part 3, but easy to break by accident). Say the base image plus app code is 50 MB — the shipped image is now roughly 550 MB. A routine one-line code fix, rebuilt and repushed, costs a 550 MB pull on every node that needs the new version, even though 500 MB of that pull is bytes that were already present in the previous version.

**Approach B — download at startup.** The image contains only the application code, the serving runtime, and a small startup script — roughly 50 MB, the same as Approach A's non-weights portion. The weights live in object storage, uploaded once, versioned by a content hash or version tag. On container start, the init step downloads the 500 MB file to a local path and verifies its checksum before the serving process starts. A routine code fix now produces a ~50 MB image pull — over 10x smaller — at the cost of a startup delay (downloading 500 MB) that Approach A simply doesn't have, because Approach A's equivalent "download" already happened during the image pull itself.

**Reasoning through the actual trade-offs:**

- **Build time.** Approach A's build time scales with weight size on every build that touches that layer; Approach B's build time is roughly constant regardless of model size, since the weights never enter the build at all.
- **Image size and pull cost.** Approach A ships ~550 MB per version, mostly redundant across versions if layering isn't handled with care; Approach B ships ~50 MB per version, consistently, because the weights are never part of the image.
- **Update cadence.** This is where the two approaches diverge most sharply depending on *what* changes. If the model updates far less often than the code (the common case — weights might be retrained monthly while code ships several times a week), Approach B's separation is a clear win: code updates stay cheap and fast, and a weights update is a separate, independent, and comparatively rare event. If, hypothetically, the model changed on every single deploy, the download-at-startup cost would be paid every time regardless of approach, and the calculus shifts — though even then, a separately versioned artifact is easier to roll back independently of a code rollback, which baking into the image makes much harder to do cleanly.
- **Cold-start cost.** Approach A has none beyond the (larger) image pull; Approach B adds an explicit download-and-verify step at container start, which is the real price of the smaller image — and the reason a production system adopting Approach B usually pairs it with warm pools, node-local caching of previously downloaded weights, or pre-pulled volumes, rather than accepting a full download on every single container start.

For almost every real production AI-serving system — where model updates are relatively infrequent compared to code deploys, and registry storage and CI cycle time both matter at scale — Approach B is the pattern worth defaulting to, with the startup-time download built carefully (checksummed, retried, and ideally cached) rather than adopted naively.

---

## Core path / Pro path

**Core path:** understand why model weights are a fundamentally different packaging problem than application code, know the separate-the-weights pattern and its trade-off, and be able to write a correct, checksum-verified startup download script.

**Pro path:** own the decision of *which* pattern fits a given deployment context (including the "must ship in the image" exception), design the layer discipline that keeps a baked-in weights layer cache-stable, and — this session's project — extend the startup script to check for an already-present, correctly-checksummed artifact before re-downloading at all, which is exactly the optimization that makes restart and scale-up fast at real model-artifact sizes.

---

## Points to Remember

- **Model artifacts are a scale problem, not a bigger version of the normal packaging problem** — multi-gigabyte weights baked into an image layer produce slow builds, slow pulls, wasted registry storage across versions, and painful CI/CD cycle times.
- **The core pattern is separating weights from the application image** — keep the image small by downloading or mounting weights at container startup instead of baking them in, trading a startup-time download/mount step (added cold-start latency) for a dramatically smaller, faster, more cacheable image.
- **When weights must ship inside the image** (air-gapped or no-network-at-runtime contexts), use a dedicated, rarely-changing layer isolated from anything that changes on every build, and be deliberate about format/compression choices for the weight files themselves.
- **A correct startup-time download does an init step, a download to a known path, a checksum verification against a known-good value, and a bounded retry on mismatch** — failing loudly if retries are exhausted rather than letting a corrupted artifact reach the serving process.
- **The worked comparison (bake-in vs. download-at-startup) shows the trade-off concretely:** dramatically smaller images and faster builds/pulls/CI cycles against an added, explicit startup cost — a trade-off that favors download-at-startup for almost every real production system, provided the startup cost is mitigated (warm pools, node-local caching) rather than ignored.

---

## Quick Check: Fill in the Blanks

1. A typical application image is megabytes in size; a model-artifact image can be __________ in size, which is a fundamentally different scale problem, not just a bigger version of the same one.
2. The core pattern for large model artifacts is to keep them __________ from the application image, downloading or mounting them at container startup instead.
3. The trade-off for a smaller, faster image under this pattern is added __________ latency, since weights now have to be fetched or attached before the container can serve traffic.
4. When weights must ship inside an image, they should sit in their own, rarely-changing __________ so an application-code change doesn't force them to be re-uploaded.
5. A startup download script should verify a __________ against a known-good value before treating a multi-gigabyte download as complete, since partial or corrupted downloads are common at that size.

**Answers:** 1. gigabytes (multi-GB) — 2. separate — 3. cold-start (startup) — 4. layer — 5. checksum

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-04/session-4.4-quiz.md`](../../assessments/quizzes/week-04/session-4.4-quiz.md) · Answer key: [`assessments/answer-keys/week-04/session-4.4-quiz-answers.md`](../../assessments/answer-keys/week-04/session-4.4-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Model Artifact Downloader.** Complete a Python startup script (standard library only) that simulates downloading a model artifact from a local "storage" directory, verifying its checksum, and retrying on a mismatch. Full instructions: [`codebase/exercises/week-04/session-4.4/`](../../codebase/exercises/week-04/session-4.4/).

## Pro path — extended challenge

Extend the startup script to support a "warm cache" scenario: before downloading anything, check whether a matching-checksum artifact already exists locally, and skip the download entirely if so — the exact optimization that matters at real model-artifact sizes for fast restarts and fast scale-up.

## What's next

Session 4.5 — **Container Registries** — covers private registries, image promotion pipelines, and retention policy, including how registries actually store and deduplicate the layered images this session just taught you to build carefully.
