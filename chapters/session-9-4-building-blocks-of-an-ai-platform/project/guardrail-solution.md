# Guardrail Solution: Platform-Level Fixes for Two Silent-Skew Incidents

This is a reference — full reasoning, not just a checklist. Real teams
could land on slightly different specifics; what should match is the
*shape* of the reasoning: both incidents need a structural fix (make the
skew impossible, not just detectable) plus a monitoring check as a backstop
for whatever the structural fix doesn't cover, and prioritization has to
weigh blast radius and build cost honestly, not just pick whichever finding
feels more urgent today.

## Part 1 — Guardrails for training/serving skew

1. **What automated check, and when.** Two checks, not one, because they
   catch different failure windows. First, a **recurring scheduled check**
   (daily or on every serving deploy) that runs exactly what
   `skew_detector.py` does — compare current live feature statistics
   against the statistics the currently-serving model was actually trained
   on — and alerts when a feature crosses into `LIKELY_SKEW`. Second, a
   **pre-deploy check on the serving pipeline itself**: any change to
   feature-computation code on the serving side should require re-running
   this comparison against a recent sample before the change ships, not
   after it's already been live for weeks. The scheduled check catches
   drift that creeps in gradually (e.g., real-world behavior shifting); the
   pre-deploy check catches an introduced bug at the moment it's introduced,
   which is what actually happened here.
2. **Required metadata.** The platform needs each feature's computation
   logic registered somewhere versioned and comparable — not just "here's a
   feature named `days_since_last_purchase`," but the actual transformation
   definition (timezone handling, window length, null-handling rule) tagged
   with a version, so a diff between the training-time definition and the
   serving-time definition is mechanically checkable, not something a human
   has to remember to eyeball. This is precisely what a feature store's
   single-definition model provides structurally — the metadata requirement
   and the feature store are the same fix, described two ways.
3. **Promotion gate.** Both directions need a gate, not just one. A change
   to the *serving* feature-computation code should be blocked from
   deploying if it would compute a materially different value than the
   registered feature definition — which structurally can't happen at all
   if serving reads from a feature store instead of maintaining its own
   parallel implementation. A change to the *training* pipeline's feature
   definition should trigger a re-evaluation of whatever's currently
   serving, since a training-side change means the currently-live model was
   trained on a definition that no longer exists. Gating only one side
   leaves the other free to drift.
4. **A feature store reduces but doesn't eliminate the need for ongoing
   monitoring.** A feature store removes the specific failure mode that
   happened here — a second, independently maintained serving-side
   implementation that a refactor could silently diverge from, because
   there's only one implementation to begin with. But it doesn't protect
   against every skew source: the *real-world distribution* of a
   correctly-computed feature can still drift over time (genuine behavior
   change, not a bug), and a feature store migration itself could introduce
   a one-time definitional change that needs the same before/after
   comparison this exercise's detector performs. The structural fix
   (feature store) and the monitoring check (`skew_detector.py`-style
   comparison) solve different halves of the problem; neither replaces the
   other.

## Part 2 — Guardrails for embedding-model-version mismatch

1. **Required metadata.** Every indexed document (or batch) needs its
   embedding-model version recorded and queryable, exactly as
   `vector_index_manifest.json` already does here — that's the minimum bar.
   Ideally the vector database itself stores this as first-class metadata
   per vector, not in a separate manifest file someone has to remember to
   check, so it's structurally impossible to query without the version
   being visible to whatever's doing the comparison.
2. **What automated check, and where.** At **query time**: before running
   similarity search, check the query's embedding-model version against the
   version(s) present in the index (or the specific documents/batches being
   searched). If a query's version doesn't match a given batch's version,
   either exclude that batch from the search results entirely, or include
   it with a visible "lower confidence — version mismatch" flag rather than
   silently ranking it as an equally trustworthy match. This is the
   platform-level enforcement this session's lesson describes — a check no
   individual team reliably builds on its own until after an incident like
   this one.
3. **Middle ground, not a hard requirement to fully re-index first.**
   Requiring a complete re-index before shipping a new embedding model
   would make embedding-model upgrades prohibitively slow and expensive for
   any organization with a large document set, which in practice means
   teams route around the requirement under deadline pressure — the same
   golden-path-vs-mandate dynamic Session 9.3 covered. The better default:
   allow the new query-time model to ship immediately, but have the
   platform automatically flag and deprioritize (not silently include)
   results from not-yet-re-indexed batches, while a background re-indexing
   job works through the backlog. This gets the query-quality improvement
   shipped quickly for newly indexed content while making the
   version-mismatch gap visible and bounded instead of invisible and
   permanent.
4. **Block the comparison outright by default, don't just warn.** A
   similarity score between vectors from different embedding spaces isn't
   "somewhat less reliable" — it's not meaningful at all, the same way
   comparing measurements in two different unit systems without converting
   isn't "somewhat less accurate," it's simply wrong. A visible warning
   that still surfaces the mismatched result treats a meaningless number as
   a slightly-worse-but-still-useful one, which is exactly the
   overconfidence that let this incident run for days before anyone
   noticed the pattern. The right default is exclusion (search only
   version-matched batches, with visibility into how much of the index that
   currently covers) with an explicit, logged override for a team that has
   a specific reason to accept degraded results temporarily — not a
   permissive default with a warning label nobody reads.

## Part 3 — Prioritization

1. **Build the vector-DB embedding-version guardrail first.** Reasoning,
   not just intuition: it's cheaper to build a first version of (the
   metadata already substantially exists in `vector_index_manifest.json`'s
   shape — the platform mostly needs to enforce a check against data it's
   already capable of recording, versus the feature-store fix, which
   requires migrating two existing, independently-built pipelines onto a
   shared system, a materially larger undertaking). It's also more likely
   to recur soon and get worse: every future embedding-model upgrade
   repeats this exact failure mode until the guardrail exists, while the
   training/serving skew incident's specific root cause (the dropped
   timezone conversion) is a one-time bug, not a class of change that
   recurs on a predictable schedule the way embedding-model upgrades do.
2. **A partial-but-safe first version of the feature-store fix**: rather
   than the full migration, start with the monitoring check alone — run
   something like `skew_detector.py` on a recurring schedule against every
   production model's key features, with alerting, before the underlying
   feature store exists. It doesn't prevent a serving-side refactor from
   introducing skew, but it shortens the detection window from "weeks,
   discovered by accident" to "one scheduled run," which is most of the
   damage-limitation value even before the structural fix ships.
3. **Both incidents took weeks to notice because nothing was actively
   comparing the relevant values on a schedule — the comparison depended on
   a person deciding to go look.** The single highest-leverage
   detection-time fix that's independent of which structural guardrail gets
   built first: stand up scheduled, automated versions of both comparisons
   (`skew_detector.py`-style feature comparison, and a query-vs-index
   version-consistency check) with alerting, even as a stopgap before
   either full guardrail exists. Detection and prevention are different
   problems with different costs — a scheduled comparison job is
   dramatically cheaper to build than a full feature store or a
   version-aware vector-DB service, and it converts "silent for weeks" into
   "flagged within a day" immediately, which is most of the harm-reduction
   value while the real structural fixes are still being built.
