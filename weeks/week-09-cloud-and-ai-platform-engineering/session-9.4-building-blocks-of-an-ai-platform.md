# Session 9.4: Building Blocks of an AI Platform

**Week:** 9 — Cloud & AI Platform Engineering
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 9.3 argued that a generic app-deployment platform doesn't automatically serve an AI team, and named three gaps in passing: model deployment, GPU scheduling, and a set of AI-specific building blocks it promised to cover here. This chapter is that promise kept. Model registries, feature stores, and vector-database infrastructure aren't exotic new inventions — they're the exact same paved-road instinct Week 4's container registry and Week 8's CD pipeline already established, applied to three problems that are specific to AI workloads and that a generic platform genuinely has no reason to have solved. Skip building these deliberately, and every team building an AI product ends up half-building their own version of each — usually missing the one property that actually makes them safe to depend on.

---

## Part 1: Model Registry — More Than a Container Registry for Weights

### The direct parallel to Session 4.5

A **model registry** is versioned storage plus metadata for trained model artifacts, and the parallel to Session 4.5's container registry is deliberate and almost exact: both exist because "the file lives on whoever trained it or built it's laptop" is not an addressable, trustworthy answer to "what's actually running in production." A model registry gives every trained model artifact a version, a stable address, and a place downstream systems — Session 8.1's promotion gates, Session 8.5's progressive rollout — can point at by exact identifier instead of "whatever's in someone's `models/` folder this week."

<div class="what-is">
<span class="label">What is... a model registry, precisely?</span>
A model registry is a versioned store for trained model artifacts (weights, checkpoints, serialized model files) plus the metadata that makes each version meaningful: which training run produced it, which dataset and code commit it was trained against, what its evaluation scores were, and its current promotion status across environments (dev, staging, prod — the same environments Session 8.1 already established). Registering a model isn't just uploading a file; it's uploading the file *and* answering "why should anyone trust this specific version enough to promote it."
</div>

### The key difference from a container registry

Here's where the parallel breaks in a way that matters. A container registry's job is mostly done once the bytes are stored, addressable, and tagged — Session 4.5's whole chapter is about tagging discipline and promotion mechanics for bytes that, once built, don't need any further judgment call to be trusted. A model artifact is different: the bytes alone don't tell you whether the model is any good. Two models can be byte-for-byte different but otherwise indistinguishable from the registry's storage layer's point of view — one might be a meaningful improvement, the other a silent regression — and nothing about "is this file stored correctly and addressable by version" answers that question at all.

That's why a model registry's **metadata is as important as the artifact bytes themselves**, in a way a container registry's metadata mostly isn't. A model registry entry needs, at minimum:

- **Lineage** — which training run, which dataset version, which code commit (and which config/hyperparameters) produced this exact set of weights, so a regression can actually be traced back to its cause instead of just its symptom.
- **Eval scores** — how this version performed against a benchmark, and against what benchmark specifically, so "is this ready to promote" has an actual number behind it instead of a vibe.
- **Promotion status** — which environment this version is currently approved for (dev/staging/prod), tying directly back to Session 8.1's environments and Session 8.5's progressive-delivery gates.

<div class="real-world">
<span class="label">A registry that stores weights but not scores doesn't support the decision it exists for</span>
Imagine a model registry that's purely a file store: `models/recsys/v47.bin`, `models/recsys/v48.bin`, addressable and versioned, nothing more. Session 8.1 already established that a promotion decision for a model needs an evaluation gate — a check CI's pass/fail concept structurally can't express. A registry with no eval-score metadata can't answer the one question that promotion gate needs answered: "did v48 score better or worse than v47 on the benchmark that matters?" The team ends up tracking that information in a separate spreadsheet, a Slack thread, or nowhere at all — which means the registry, despite doing its one job (storing versioned files) perfectly, doesn't actually support the decision the rest of the platform was built to make. A model registry that stores bytes without lineage and eval scores is a container registry wearing a model registry's name.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A model registry is versioned storage plus metadata for trained model artifacts — the direct parallel to Session 4.5's container registry, applied to weights instead of images.</li>
<li>Unlike a container registry, a model registry's metadata — lineage (training run, dataset, code commit) and eval scores (against what benchmark) — is as important as the artifact bytes, because the bytes alone don't say whether the model is any good.</li>
<li>A registry that stores weights but not eval scores or lineage can't support the promotion-gate decisions Session 8.1 and 8.5 already established are necessary — it's a file store wearing a model registry's name.</li>
</ul>
</div>

---

## Part 2: Feature Store — Solving Training/Serving Skew by Construction

### The same feature, computed twice, silently differently

A **feature store** is a shared, consistent source of computed features used by *both* the training pipeline and the live serving path. To see why that matters, look at the problem it exists to solve: **training/serving skew**. A model is trained offline against a batch of historical data — a feature like "user's average order value over the last 30 days" gets computed once, by an offline pipeline, for every training example. At serving time, that same feature needs to be computed again, live, for a real-time prediction — by a completely different piece of code, usually written by a different engineer, running in a different system, under different latency constraints.

If those two computations aren't *exactly* the same — a different time window, different null-handling, a subtly different rounding rule, a timezone difference nobody thought to check — the model was trained on one distribution of that feature and is being fed a *different* distribution of the same feature name at serving time. Nothing throws an error. The model doesn't know its input changed shape; it just quietly produces worse predictions, because it's making decisions based on a feature that no longer means what it meant during training.

<div class="what-is">
<span class="label">What is... training/serving skew, precisely?</span>
Training/serving skew is a mismatch between how a feature is computed offline (during training) and how the same-named feature is computed online (at serving time) — different logic, different time windows, different edge-case handling — that causes the model to receive inputs at serving time that don't match the distribution it was actually trained on. It's one of the most common, hardest-to-detect real ML production bugs specifically because it's silent: no exception, no failed health check, no obviously broken output — just a model that's mysteriously gotten worse, with no error anywhere pointing at why.
</div>

### Why "same logic, twice" isn't a reliable fix

The naive fix — "just make sure the training feature-engineering code and the serving feature-engineering code compute things the same way" — sounds sufficient and isn't, because it depends entirely on *discipline*: two different code paths, maintained by different people, under different pressures, staying in sync forever, with no mechanism forcing them to. A refactor of the serving path six months from now doesn't automatically know it needs to stay bit-for-bit consistent with an offline pipeline it may not even be visible to the engineer making the change. That's exactly the shape of failure the worked scenario below shows.

<div class="real-world">
<span class="label">Worked scenario: the recommendation model that quietly got worse for weeks</span>
A recommendation model uses a feature, <code>days_since_last_purchase</code>, computed by both an offline training pipeline and the live serving path. Both originally computed it the same way: take the purchase timestamp, convert to the user's local timezone, subtract from now, express in days. A routine refactor of the *serving* path — done for an unrelated performance reason, by an engineer with no context on the training pipeline's internals — switches the serving computation to use UTC directly, skipping the local-timezone conversion step "since it's one less lookup and normally doesn't matter much." The offline training pipeline is untouched and still converts to local time first. The change is a single line. It passes code review, because nothing about it looks wrong in isolation — it's a small, sensible-looking simplification. Predictions get quietly worse for every user whose local timezone differs meaningfully from UTC, because the feature values the live model now receives are systematically shifted from the distribution it was trained on. No alert fires. No dashboard turns red. The team eventually notices a slow, hard-to-pin-down decline in recommendation click-through rate over several weeks, and only tracks it down when someone finally pulls a sample of live feature values and compares them side by side against the offline training data for the same users — and finds the two numbers never actually match.
</div>

### What a feature store actually fixes

A feature store's entire value proposition is making the *same* feature-computation logic and the *same* computed values available to both training and serving — eliminating the skew gap **by construction**, not by asking two separate teams to stay disciplined forever. Concretely: a feature is defined once, in one place, with one transformation logic; the feature store computes and stores that feature's values (for both historical training data and live low-latency lookups at serving time); and both the training pipeline and the serving path read from the *same* store instead of each independently reimplementing the same computation. There's no longer a second code path that can silently drift, because there's only one.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Training/serving skew happens when the same-named feature is computed differently offline (training) and online (serving) — a silent mismatch with no error, just quietly degraded predictions.</li>
<li>"Keep the two code paths in sync through discipline" isn't reliable — different teams, different pressures, no mechanism forcing agreement, exactly what let a one-line UTC-vs-local-time refactor quietly regress a recommendation model for weeks before anyone compared training and serving values side by side.</li>
<li>A feature store's value is making the same feature-computation logic and values available to both training and serving, eliminating the skew gap by construction rather than by hoping two teams stay in sync forever.</li>
</ul>
</div>

---

## Part 3: Vector-DB Infrastructure — the Same Skew Problem, for Retrieval

### The indexing pipeline underneath RAG

**Vector-database infrastructure** is the retrieval layer underneath RAG (retrieval-augmented generation) systems: an **indexing pipeline** that takes documents, runs them through an embedding model to produce vectors, and inserts those vectors into a vector database for fast similarity search. At query time, the incoming query gets embedded the same way and the vector database returns the documents whose vectors are closest to it. Framed as a platform building block rather than something every team reinvents, a vector-DB service is the RAG equivalent of what a feature store is for prediction features — shared retrieval infrastructure instead of each team hand-rolling their own indexing pipeline, half of them getting a subtle detail wrong.

### Embedding-model versioning is the exact same failure shape

Here's the part that makes this section belong next to feature stores rather than standing alone: vector search has its own version of training/serving skew, and it's just as silent. If the embedding model used to index existing documents differs from the embedding model used to embed a new incoming query — even a minor version bump of what's ostensibly "the same" embedding model — the similarity search is comparing vectors from two genuinely different vector spaces. Distances and similarity scores computed between vectors from different embedding models are not meaningful; nearest-neighbor search still *runs* and still *returns results*, because nothing about the math throws an error when you compare vectors from mismatched spaces — it just returns bad, semantically unrelated results with total confidence and no error message anywhere.

<div class="what-is">
<span class="label">What is... an embedding-model version mismatch, precisely?</span>
An embedding-model version mismatch happens when documents were indexed (embedded and inserted into the vector database) using one version of an embedding model, and a later query is embedded using a different version — even a "minor" update from the same provider. Because different embedding models (and often different versions of the same model) place semantically similar content at different coordinates in different-dimensional or differently-structured vector spaces, comparing a query vector from one space against document vectors from another produces similarity scores that are numerically valid but semantically meaningless — the database returns *something*, ranked with confidence, and there's no error anywhere to signal that the comparison itself was invalid.
</div>

<div class="real-world">
<span class="label">Same skew shape, different layer</span>
This is structurally identical to Part 2's feature-store problem, just one layer over: in both cases, two different computations of "the same" thing (a feature value, an embedding vector) drift apart silently, and a downstream system (a prediction model, a similarity search) keeps producing output with no error thrown, because nothing in the system's control flow was ever designed to notice that the *meaning* of its input quietly changed. A model retraining on skewed features degrades gradually and invisibly; a RAG system querying against a re-embedded index with a stale embedding model degrades the same way — confidently wrong retrieval, with the generation model then producing a fluent, plausible-sounding answer built on documents that were never actually the closest match to the query at all.
</div>

### What a platform-level vector-DB service does that individual teams struggle to

A platform-level vector-DB service can enforce and track exactly which embedding-model version indexed which documents, and **block or flag a query embedded with a mismatched version** before it ever reaches the similarity search — in a way that's genuinely harder for every individual team to get right on their own, because it requires metadata discipline (recording the embedding-model version alongside every indexed vector) and an enforcement point (checking that version against the query's embedding-model version before running the search) that most teams, left to their own devices, don't build until *after* the first silent-bad-retrieval incident, if ever. The platform building this once, correctly, means every team consuming the vector-DB service inherits that protection automatically instead of needing to reinvent — or forget to build — it themselves.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Vector-DB infrastructure is an indexing pipeline (embed documents, insert vectors) plus similarity search at query time — the retrieval layer underneath RAG.</li>
<li>An embedding-model version mismatch between indexing and query time is the exact same silent-skew failure shape as training/serving skew — the similarity search still runs and returns confident results, just semantically meaningless ones, with no error anywhere.</li>
<li>A platform-level vector-DB service can enforce and track embedding-model-version consistency and block a mismatched query before it reaches search — a control most individual teams don't build until after their first silent-bad-retrieval incident.</li>
</ul>
</div>

---

## Part 4: The Paved Road, Made Concrete

### What "for free" actually means here

Session 9.3 argued that a paved road's value is absorbing shared complexity once, correctly, instead of every team re-solving — and likely misconfiguring — the same problem independently. Model registries, feature stores, and vector-DB infrastructure are what that argument looks like once it's concrete rather than abstract. A team onboarding onto an AI platform's golden path gets all three **wired correctly by default**: a model registry that actually tracks lineage and eval scores (not just files), a feature store that structurally prevents the training/serving skew a hand-rolled two-pipeline setup would silently reintroduce, and a vector-DB service that enforces embedding-model-version consistency instead of trusting every team to remember to check it themselves.

The alternative — every team building their own version of each — doesn't just cost duplicated engineering effort, the way a hand-rolled Kubernetes manifest costs duplicated YAML. It specifically reintroduces the exact skew bugs this session spent two full parts on, because a team building its feature pipeline from scratch under deadline pressure is far more likely to end up with two subtly different computations for training and serving than a team that gets a feature store where there's only ever one computation to begin with. The building blocks aren't just convenient — the whole reason they're worth building once, platform-wide, is that the failure mode they prevent is easy to introduce and extremely hard to detect after the fact.

<details class="go-deeper">
<summary>Go Deeper: if a team's already shipping a model without any of this, what's the highest-leverage piece to add first?</summary>
<p>
Usually the feature store, if the model is a prediction model, or embedding-version tracking, if it's a RAG system — not the model registry, even though it sounds like the most foundational piece. The reasoning: a missing model registry costs you *traceability* (which is bad, and worth fixing), but a missing feature store or missing embedding-version tracking costs you *silent, undetectable prediction quality decay in production right now*, which is a materially worse failure mode because nobody even knows to go looking for it until user-facing metrics have already degraded for weeks. Traceability gaps are visible the moment someone asks "where did this model come from" and gets a shrug. Skew gaps are invisible until someone happens to compare training and serving values side by side — which is exactly what didn't happen in this session's worked scenario until weeks had already passed.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Model registry, feature store, and vector-DB infrastructure are Session 9.3's "paved road" argument made concrete — a team onboarding gets all three wired correctly by default instead of building their own, likely-flawed version of each.</li>
<li>Every team hand-rolling its own version doesn't just duplicate engineering effort — it specifically reintroduces the training/serving and embedding-version skew bugs a platform-level building block prevents by construction.</li>
<li>These building blocks matter because the failure mode they prevent — silent, undetectable quality decay — is easy to introduce and extremely hard to catch after the fact, unlike a missing registry's traceability gap, which is at least visible the moment someone asks.</li>
</ul>
</div>

---

## Points to Remember

- **A model registry is versioned storage plus metadata for trained artifacts** — the direct parallel to Session 4.5's container registry, but unlike a container registry, its metadata (lineage, eval scores, promotion status) is as important as the bytes, because the bytes alone don't say whether the model is any good.
- **Training/serving skew is a silent mismatch between how a feature is computed offline vs. online** — no error, just a model quietly fed a different distribution than it was trained on, degrading predictions with nothing pointing at why.
- **A feature store eliminates that gap by construction** — one definition, one computation, read by both training and serving — instead of relying on two separate code paths staying in sync through discipline alone.
- **Vector-DB infrastructure has the identical failure shape, one layer over**: an embedding-model version mismatch between indexing and query time makes similarity search return confident, numerically valid, semantically meaningless results, with no error anywhere.
- **A platform-level vector-DB service can enforce and track embedding-model-version consistency** and block a mismatched query — a control most individual teams don't build until after their first silent-bad-retrieval incident.
- **These three building blocks are Session 9.3's paved-road argument made concrete** — a team onboarding gets all three wired correctly by default, instead of every team reinventing (and likely half-building, with the skew bug lurking) their own version.
- **The reason these matter more than they might first appear to**: the failure mode they prevent is silent and hard to detect, unlike a missing registry's traceability gap, which is at least visible the moment someone asks "where did this come from."

---

## Quick Check: Fill in the Blanks

1. A model registry's __________ — lineage and eval scores — is as important as the artifact bytes themselves, unlike a container registry.
2. Training/serving __________ happens when the same-named feature is computed differently offline and online, silently degrading predictions with no error thrown.
3. A __________ __________ eliminates training/serving skew by construction — one feature definition, read by both training and serving.
4. An embedding-model version __________ between indexing and query time makes similarity search return confident but semantically meaningless results.
5. A platform-level vector-DB service can enforce and track which __________ __________ __________ indexed which documents, and block a mismatched query.
6. These AI-specific building blocks are Session 9.3's __________ __________ argument made concrete.

**Answers:** 1. metadata — 2. skew — 3. feature store — 4. mismatch — 5. embedding model version — 6. paved road

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-09/session-9.4-quiz.md`](../../assessments/quizzes/week-09/session-9.4-quiz.md) · Answer key: [`assessments/answer-keys/week-09/session-9.4-quiz-answers.md`](../../assessments/answer-keys/week-09/session-9.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"How is a model registry similar to a container registry, and how is it critically different? What breaks if a model registry only stores the weights and nothing else?"*
2. *"Explain training/serving skew concretely — how does it happen, and why is it so hard to detect compared to a normal bug?"*
3. *"What does a feature store actually fix, mechanically? Why isn't 'just keep the training and serving code in sync' a reliable substitute?"*
4. *"Explain the embedding-model-version mismatch problem in a RAG system. Why doesn't the similarity search just fail or throw an error when it happens?"*
5. *"Why should model registries, feature stores, and vector-DB infrastructure be platform-level building blocks instead of something each team builds for itself?"*

---

## Core path — guided activity

**Build a training/serving skew detector.** You'll write a small Python script that compares `training_feature_stats.json` (per-feature summary statistics — mean, min, max, null rate — computed from the offline training pipeline) against `serving_feature_stats.json` (the same features' statistics computed from live serving traffic over a recent window), and flags which features have drifted meaningfully beyond a tolerance threshold, distinguishing small/expected variance from likely skew. This is the same declared-vs-observed comparison shape as Session 7.1's infrastructure drift detector, applied to feature distributions instead of infrastructure config. Full instructions: [`codebase/exercises/week-09/session-9.4/`](../../codebase/exercises/week-09/session-9.4/).

## Pro path — extended challenge

You'll design **platform-level guardrails for a company that hit both failure modes this session covers at once** — a training/serving skew finding and a vector-DB embedding-model-version mismatch finding, discovered around the same time — deciding what automated checks, required metadata, and promotion gates should have caught each one before it reached production, and prioritizing which to build first given limited platform-engineering capacity. Full instructions: [`chapters/session-9-4-building-blocks-of-an-ai-platform/project/index.html`](../../chapters/session-9-4-building-blocks-of-an-ai-platform/project/index.html).

## What's next

Session 9.5 — **The LLM Gateway / Routing Layer** — takes this session's paved-road argument one layer up the stack: the shared infrastructure that sits between every team's application code and the LLM providers themselves, handling routing, fallback, cost tracking, and rate limiting so no individual team has to build it alone.
