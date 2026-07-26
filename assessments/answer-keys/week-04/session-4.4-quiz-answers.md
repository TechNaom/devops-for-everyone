# Session 4.4 Quiz — Answer Key

## 1. Multiple choice

**Answer: B**

Multi-gigabyte weights baked into an image layer compound into several distinct, real costs: slow builds (every build touching that layer writes the full weight size to disk), slow pulls (every node, CI runner, or developer machine pays the full transfer cost on every relevant pull), wasted registry storage (versions that aren't perfectly cache-stable each store a near-duplicate copy of the same weights), and slower CI/CD cycles overall (pipeline runs scale with model size instead of code-change size). (A), (C), and (D) are all factually wrong — there's no hard Docker size limit, and large layers are not automatically excluded from anything.

## 2. Multiple choice

**Answer: C**

The recommended default is to keep model weights out of the image entirely, downloading them from object storage or a model registry (or mounting a volume that already has them) at container startup — keeping the image itself small, fast to build, and fast to pull, while the weights version independently. (A) addresses format, not the structural problem; (B) and (D) are real layer-discipline tactics for the *exception case* (Part 3, when weights must ship in the image) but not the core recommended pattern.

## 3. Short answer

**Model answer:** You gain a dramatically smaller, faster-to-build, faster-to-pull, and more cacheable image — a code-only change produces a code-only-sized image diff instead of a multi-gigabyte one, and registry storage and CI cycle time no longer scale with model size. What you give up is a startup-time cost: the container now has to download or mount the weights before it can start serving traffic, adding cold-start latency that a baked-in image doesn't have. That cost is real and gets paid repeatedly under frequent scaling/rescheduling unless mitigated (warm pools, node-local caching of already-downloaded weights).

**Grading guidance:** Full credit requires naming the image-size/build/pull benefit AND the added cold-start/startup-latency cost explicitly, not just one side.

## 4. Short answer

**Model answer:** The weights should be copied into their own dedicated `COPY` instruction, positioned so that nothing which changes on every build (application code, dependency manifests, config files) sits in the same layer or invalidates the weights layer's cache. Docker layers are reused from cache when their content and their position relative to earlier layers are unchanged, so an isolated, rarely-touched weights layer stays cached — and isn't re-pushed to the registry — across ordinary code changes. If the Dockerfile instead combines code and weights into a single `COPY . .` (or otherwise orders things so an earlier, frequently-changing layer invalidates the weights layer), a routine code change forces the weights to be rebuilt and re-uploaded on every single build, silently defeating the entire point of using a dedicated layer.

**Grading guidance:** Full credit requires describing layer cache invalidation correctly (unchanged content + unchanged position = reused) and naming the concrete failure (combined `COPY` or bad ordering forcing needless re-upload).

## 5. Scenario

**Model answer:**

(a) At 4 GB, a partial or corrupted download is a realistic, common outcome rather than a rare edge case — network interruptions, timeouts, and storage hiccups all become more likely the longer a transfer runs, and a truncated file can easily look "present" (the file exists on disk) without actually being complete or correct. Checksum verification is the only reliable way to confirm the bytes on disk actually match what was uploaded, since file size or mere presence alone doesn't guarantee correctness.

(b) On a checksum mismatch, the script should retry the download (with a bounded number of attempts and ideally a backoff) rather than proceeding, and if retries are exhausted, fail loudly and refuse to let the serving process start with that artifact. Proceeding to load a corrupted file anyway is worse than a loud failure because a corrupted model can load "successfully" from a code perspective and still produce plausible-looking but wrong output — a silent correctness failure in production that's far harder to notice and diagnose than a container that simply refuses to start.

**Grading guidance:** Full credit requires connecting checksum verification to the increased likelihood of partial/corrupted downloads at multi-GB size, AND explaining why silently proceeding on a mismatch is worse than a loud failure (wrong output vs. an obvious non-start).

## 6. Multiple choice

**Answer: B**

In almost every real production system, model weights change far less often than application code (weights might be retrained monthly or less; code deploys many times a week) — separating them means routine code deploys stay fast and cheap, and weight updates become an independent, comparatively rare, separately versioned event. (A) has the relative update frequency backwards; (C) is factually false (Docker caches binary-data layers the same as any other layer, based on content and position); (D) is wrong — download-at-startup does not eliminate cold-start latency, it introduces it, which is exactly the trade-off the chapter names explicitly.
