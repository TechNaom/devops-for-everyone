# Session 13.4: Real-World Case Study Day II + Capstone Build Day II

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

This session does two things in one sitting, on purpose: a second case study — `meridian-health`'s nine-day stale retrieval index — and corvus-desk's M3 milestone, observability, security, and FinOps. They're paired deliberately, not just scheduled together. meridian-health's incident is a retrieval-freshness failure that nobody caught because nobody was watching the specific signal that would have caught it — and M3 is exactly where corvus-desk either builds that watching in from the start, or doesn't. If Session 13.2 was about applying someone else's incident to a design decision *before* building it, this session closes the loop: read the incident, then build the exact observability layer that would have caught it, for your own system.

---

## Part 1: Case Study — meridian-health's Nine-Day Stale Index

### The company and the setup

`meridian-health` is a hospital network running an internal clinical-documentation assistant — a RAG system that retrieves relevant clinical protocol documents to help physicians draft visit summaries and check protocol details during patient visits. The retrieval index is rebuilt nightly by a scheduled reindex job that pulls the latest version of every protocol document from the hospital network's document management system and re-embeds anything that changed.

### The incident

On a **Tuesday in early 2026**, the reindex job's connection to the document management system began failing partway through its run — a credential rotation on the document system's side had invalidated the reindex job's service account token without anyone coordinating the change. The job's error handling caught the connection failure, logged it, and **exited with a non-zero status** — but nothing was actually watching that exit code. The job scheduler recorded the run as "completed," because from the scheduler's point of view, the job *did* run to completion; it just failed internally partway through and exited early, which the scheduler had no configured rule to distinguish from a clean run. **The retrieval index stopped updating and nobody knew.**

Over the following **nine days**, the assistant kept serving protocol retrievals against an index that grew progressively staler as real protocol updates continued to land in the document system without ever reaching the index. **Roughly 1,140 clinical queries were served against the stale index** during that window. On day nine, a physician using the assistant to check a medication-interaction protocol noticed the retrieved guidance didn't match a protocol update she personally remembered being announced days earlier — she flagged it to the platform team rather than acting on the stale guidance, which is the only reason this stayed a near-miss rather than an actual patient-safety incident.

<div class="real-world">
<span class="label">Why "the job ran" isn't the same claim as "the index is fresh"</span>
This is the exact same category of mistake Session 12.5's material on decommissioning covers from a different angle: a claim about a process having executed ("the job ran," "we stopped developing the model") is not the same claim as a claim about the actual state of the system ("the index is current," "the endpoint is actually torn down"). meridian-health's scheduler correctly reported that a job ran; it had no way to report — because nobody built the check — whether that job actually accomplished the thing it exists to do.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>meridian-health's nightly reindex job failed partway through after a credential rotation invalidated its service account token, but exited in a way the job scheduler recorded as "completed."</li>
<li>Nobody was watching the job's actual exit code or the index's actual freshness — only whether the scheduler believed the job ran.</li>
<li>The index went stale for 9 days; roughly 1,140 clinical queries were served against it before a physician caught the mismatch by memory, not by any system alert.</li>
</ul>
</div>

---

## Part 2: The Fix, and Why It's an Observability Problem First

### Naming the root cause

**Symptom**: a physician noticed retrieved guidance that didn't match a protocol update she remembered. **Root cause**: there was no monitored signal for retrieval-index freshness at all — the system had no way to distinguish "the reindex job completed successfully and the index is current" from "the reindex job exited early and the index is nine days stale," because nobody had defined index freshness as a thing worth watching in the first place. **Contributing factor**: the credential rotation that triggered the failure happened without cross-team coordination — a process gap, not the reason the staleness went undetected for nine days.

`meridian-health`'s fix, once identified, was almost entirely an observability change, not a retrieval-architecture change: **expose `index_last_updated_timestamp` as a first-class metric**, alongside the reindex job's actual exit code (not just "did the scheduler consider this run complete"), and **alert if the index's age exceeds a defined freshness SLO** — meridian-health set 26 hours (comfortably past the nightly job's expected cadence, tight enough to catch a single missed run before it compounds). Within the first month of the fix being live, the alert fired twice — both times on a real reindex failure, both caught and resolved within the same day, long before staleness could accumulate anywhere near nine days again.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">meridian-health-before-after.txt</span>
</div>
<pre><code>BEFORE:
  monitored signal:        "did the scheduler mark the job complete?"
  index freshness metric:  none exposed at all
  staleness detected:      day 9, by a physician's memory
  queries served stale:    ~1,140

AFTER (index_last_updated_timestamp exposed + 26h freshness SLO + alert):
  monitored signal:        actual index age, independent of scheduler status
  alert fired:             twice in the first month, both real reindex failures
  time to detection:       same day, both times
  queries served stale:    0 (caught before any user-facing staleness)</code></pre>
</div>

<details class="go-deeper">
<summary>Go Deeper: why 26 hours, and not something tighter like 6 hours?</summary>
<p>
Because the freshness SLO has to be set against the actual cadence of the thing it's watching, the same discipline Session 10.3 built out for SLOs generally — the reindex job runs nightly, so a threshold has to give the job's normal schedule room to complete (including a reasonable retry window) without generating a false alarm every night the job happens to run a little late. Session 10.4's AI-observability material makes the same point about latency percentiles: a threshold set without reference to the system's actual normal behavior either fires constantly on noise (and gets ignored) or never fires until the problem is already severe. 26 hours gives one full missed nightly run room to be caught on the *next* scheduled run's window, while still catching a genuinely broken pipeline well before day nine.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Root cause: no monitored signal for retrieval-index freshness existed at all — the system distinguished "job marked complete" from nothing else.</li>
<li>The fix: expose `index_last_updated_timestamp` as a first-class metric and alert on a 26-hour freshness SLO, set against the job's actual nightly cadence.</li>
<li>The alert fired twice in its first month, both on real failures, both caught same-day — versus nine days and ~1,140 stale-served queries before the fix.</li>
</ul>
</div>

---

## Part 3: corvus-desk's M3 — Observability and Security

### Building the freshness check corvus-desk needs from the start

corvus-desk retrieves from an internal-docs corpus the same way meridian-health's assistant retrieves from clinical protocols — which means it has the exact same freshness-monitoring gap available by default unless M3 closes it deliberately. **Core path**: expose `index_last_updated_timestamp` as a metric from day one, and wire one real alert to it — this is M3's specific acceptance bar (Session 13.1): one SLO with a real alerting rule attached. **Pro path**: set the freshness SLO's threshold against corvus-desk's own actual reindex cadence (not meridian-health's 26 hours copied without adaptation), and justify the number the way Sub-topic 2's Go Deeper argues for.

Security follows the same "build it in, don't bolt it on" logic. Secrets — the model provider's API key, the account-status tool's internal API credential — are pulled from a vault at runtime (Week 11.2), never hardcoded or committed. The infrastructure-layer prompt-injection boundary from Session 13.3's M2 tool gateway *is* corvus-desk's security layer for this milestone — M3 doesn't add a second, separate defense, it verifies the one M2 already built actually holds under a documented adversarial test, and writes that test down as part of M3's evidence.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>corvus-desk has the same retrieval-freshness gap meridian-health had by default — M3 closes it by exposing `index_last_updated_timestamp` and wiring a real alert, satisfying M3's own acceptance bar.</li>
<li>The freshness SLO's threshold should be set against corvus-desk's actual reindex cadence, not copied from meridian-health's 26 hours without adaptation.</li>
<li>Security for M3 means verifying, in writing, that M2's tool-gateway enforcement holds — not building a second, separate defense layer.</li>
</ul>
</div>

---

## Part 4: corvus-desk's M3 — Cost Attribution, Worked

### The acceptance bar, and what "100%, no unknown bucket" actually requires

M3's cost-attribution acceptance bar (Session 13.1): a sample token-usage log is 100% attributed to a requesting team, with no "unknown" bucket. This sounds simple and is where most first attempts quietly fail — a token-usage log with 40 rows and a requesting-team field that's populated for 38 of them and blank for 2 does not meet this bar; "mostly attributed" is not "100% attributed," the same all-or-nothing standard Session 11.5's showback/chargeback material built its whole argument around.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">cost_attribution_check.py (excerpt)</span>
</div>
<pre><code>def attribution_rate(usage_log: list[dict]) -> float:
    attributed = sum(1 for row in usage_log if row.get("team") not in (None, "", "unknown"))
    return attributed / len(usage_log) if usage_log else 0.0

# M3's acceptance bar requires this to equal exactly 1.0 -- not "close to."
assert attribution_rate(sample_log) == 1.0, "M3's cost-attribution bar is not met"</code></pre>
</div>

The practical fix for the two blank rows in a real corvus-desk build was tracing them to a specific gap: requests routed through a scheduled batch job (a nightly digest of unresolved tickets) that authenticated with a service account instead of a per-request user token, so the gateway had no team to attribute the request to at request time. The fix wasn't a monitoring change — it was tagging the service account itself with a fixed `team: support-platform-batch` label at the gateway's authentication layer, so every request from that account carries an attributable team by construction, the same "fix it at the source, not in the report" principle Session 11.5 applied to token-cost attribution generally.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>M3's cost-attribution bar is a hard 100%, not "mostly" — a single unattributed row fails the check, the same all-or-nothing standard Session 11.5 built showback/chargeback around.</li>
<li>A real gap (two unattributed rows) traced to batch-job requests authenticating with a service account instead of a per-request user token.</li>
<li>The fix tags the service account itself with a fixed team label at the authentication layer — fixed at the source, not patched in the reporting layer.</li>
</ul>
</div>

---

## Points to Remember

- **meridian-health's root cause**: no monitored signal for retrieval-index freshness existed — "the job was marked complete" and "the index is current" were treated as the same claim when they aren't.
- **The incident's numbers**: 9 days stale, roughly 1,140 clinical queries served against the stale index, caught by a physician's memory rather than any system alert.
- **The fix**: expose `index_last_updated_timestamp` as a first-class metric, alert on a 26-hour freshness SLO set against the job's actual cadence — the alert then fired twice in its first month, both caught same-day.
- **corvus-desk's M3 has the identical freshness gap by default** — closing it (a metric + a real alert) is the specific mechanism behind M3's own acceptance bar.
- **M3's security work verifies M2's enforcement holds**, in writing, rather than building a second, separate defense layer.
- **M3's cost-attribution bar is a hard 100%, no unknown bucket** — a real gap traced to service-account-authenticated batch requests was fixed at the authentication layer, not the reporting layer.

---

## Quick Check: Fill in the Blanks

1. meridian-health's reindex job exited with a non-zero status, but the job __________ recorded the run as "completed" anyway.
2. The retrieval index went stale for __________ days before anyone noticed.
3. Roughly __________ clinical queries were served against the stale index.
4. The fix exposed __________ as a first-class metric and alerted on a __________-hour freshness SLO.
5. In the first month after the fix, the alert fired __________ times, both caught the same day.
6. M3's cost-attribution acceptance bar requires __________% attribution with no "unknown" bucket.
7. The two unattributed rows traced to requests authenticated with a __________ account instead of a per-request user token.

**Answers:** 1. scheduler — 2. 9 (nine) — 3. 1,140 — 4. index_last_updated_timestamp; 26 — 5. 2 (two) — 6. 100 — 7. service

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.4-quiz.md`](../../assessments/quizzes/week-13/session-13.4-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.4-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"Explain meridian-health's incident: why did nobody notice a stale retrieval index for nine days?"*
2. *"Why is 'the job was marked complete' a different claim from 'the data is current,' and where else does this same mistake show up?"*
3. *"How would you decide the right freshness SLO threshold for a scheduled reindex job?"*
4. *"What does '100% cost attribution, no unknown bucket' actually require, and why is 'mostly attributed' not good enough?"*
5. *"Design the observability and security layer you'd build for a RAG system's M3 milestone, from scratch."*

---

## Core path — guided activity

**Build a freshness and attribution auditor.** You'll write a small Python script that checks a set of index-freshness readings against an SLO threshold and a token-usage log against the 100%-attribution bar, flagging any violation of either. Full instructions: [`codebase/exercises/week-13/session-13.4/`](../../codebase/exercises/week-13/session-13.4/).

## Pro path — extended challenge

You'll build **corvus-desk's own M3 milestone** — a freshness metric and real alert, a written verification of M2's tool-gateway enforcement, and a cost-attribution report that actually hits 100% against a real gap you have to trace and fix. Full instructions: [`chapters/session-13-4-real-world-case-study-day-ii-and-capstone-build-day-ii/project/index.html`](../../chapters/session-13-4-real-world-case-study-day-ii-and-capstone-build-day-ii/project/index.html).

## What's next

Session 13.5 — **Mock Technical & System-Design Interviews (AI Architect Track)** — is where the discipline of defending everything built and analyzed so far, under real follow-up questions, gets rehearsed directly.
