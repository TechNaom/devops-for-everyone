# Session 1.4 Quiz — Answer Key

## 1. Multiple choice

**Answer: C**

The software delivery lifecycle is largely linear and event-driven — an artifact is inert between deploys and only changes when someone ships a commit. The ML/AI lifecycle is cyclical: because a system's behavior depends on data and the real-world input distribution as well as code, it can degrade with zero commits and zero deploys, purely because the world it operates in shifted. (A) understates the difference (it's a difference in kind, not just count); (B) has the labels backwards; (D) ignores the entire premise of this session.

## 2. Multiple choice

**Answer: C**

LLM output is non-deterministic — the same input can legitimately produce differently-worded, equally-correct output across runs, and can also shift silently across model/prompt versions. Exact-match assertions treat any wording difference as a failure, producing false-positive noise regardless of actual output quality. (A) and (B) are factually wrong about LLM determinism; (D) is the opposite of recommended practice.

## 3. Short answer

**Model answer:** Traditional software dependencies are code libraries, pinned to specific versions in a lockfile, changed deliberately via a commit that shows up in a diff and a changelog — a mature, well-understood model. ML/AI systems depend on data (training data, fine-tuning sets, or documents retrieved for RAG) that changes on its own schedule, disconnected from any code release, and has no cheap equivalent of `git diff` for a multi-gigabyte dataset. A concrete problem a code review wouldn't catch: a RAG system's document store can accumulate outdated or duplicate documents over time, degrading retrieval quality, while the application's code — and therefore every code review and deploy audit — shows nothing wrong at all, because nothing about the code changed.

**Grading guidance:** Look for (1) the code-dependency vs. data-dependency contrast, and (2) a specific example of silent behavior change with no code-level trace (RAG document staleness, training data shift, etc.) — not just "data can change."

## 4. Short answer

**Model answer:** Drift is when a model or prompt that performed well at launch degrades in production purely because the real-world input distribution (or the relationship between inputs and correct outputs) shifted — with no code change, no redeploy, and often no data change on the engineering team's side at all. Traditional DevOps monitoring watches infrastructure health signals — uptime, latency, error rate, CPU/memory — that are built around the assumption that behavior only changes on deploy. Drift produces none of those symptoms: the service stays up, latency stays normal, error rates stay near zero, while the actual quality/usefulness of outputs quietly erodes. None of the standard signals are built to measure output quality at all, so a dashboard can look perfectly green the entire time drift is happening.

**Grading guidance:** Full credit requires naming that infrastructure metrics don't measure output quality, not just restating the definition of drift.

## 5. Scenario

**Model answer:**

(a) Most likely explanation: the product changed underneath the AI system in ways nobody wired into the model or prompt — e.g., new pricing tiers, a shortened return/refund policy, or a wave of tickets about a since-fixed bug shifted the real-world distribution of incoming tickets. The golden dataset the system was evaluated against at launch reflected tickets from three months ago and no longer represents what the system is actually seeing today. This is data/input drift, not a code regression — nothing about the code or prompt changed, so there's no deploy to point to and no diff to review.

(b) A monitoring approach that would catch it: periodically sampling live production inputs and comparing their statistical profile (vocabulary, topic distribution, ticket length) against the golden dataset's profile, alerting when they diverge past a threshold — or tracking a proxy quality signal over time, such as the rate at which human agents override the suggested category, and alerting when that rate creeps upward. Either approach directly measures whether the system's real-world inputs or effectiveness have shifted, which uptime/latency/error-rate dashboards were never built to detect.

**Grading guidance:** Full credit requires (1) identifying drift/distribution shift specifically (not just "the model got worse"), (2) explaining why it's disconnected from any code change, and (3) naming a concrete detection method beyond "check the logs more."

## 6. Multiple choice

**Answer: B**

Golden-dataset evaluation with acceptable-range or property-based checks (similarity thresholds, required facts present, forbidden content absent, format/latency constraints) replaces exact-match string equality precisely because non-deterministic output makes exact-match testing unreliable. (A) is wrong — automated evaluation is possible, just structured differently; (C) misses the actual problem (running a bad test more often doesn't fix it); (D) confuses training-code tests with output evaluation, which test different things entirely.
