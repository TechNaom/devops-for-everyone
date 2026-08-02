# Policy Worksheet: The Complete AI-Specific Observability Dashboard and Alerting Policy

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — A signal and a severity tier for each of the four incidents

For each incident from `incident_history.json`, decide: what specific
AI-specific signal (from Session 10.4's four categories — token cost,
per-model latency, drift, quality proxy) would have caught it, what
threshold you'd set, and whether that signal firing should be a **PAGE**
(wakes someone up now) or a **DAILY_REVIEW** (shows up in a report someone
looks at once a day, no page) — and justify the tier, not just the
threshold.

| Incident | Signal that would have caught it | Threshold | PAGE or DAILY_REVIEW | Why |
|---|---|---|---|---|
| INC-1: tripled tokens | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-2: frontier latency regression hidden by blended metric | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-3: new product line drift | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-4: hallucination episode, proxy suppressed by UI change | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just these four incidents

A policy that only covers these four specific incidents is useless the
moment a *different* one shows up next quarter. State a general rule for
each signal category:

1. **Token-cost / per-request cost tracking** — rule: ___FILL_ME___. What's
   the right comparison baseline (yesterday? a rolling 7-day average? a
   fixed number from last quarter's planning)? What tolerance multiplier
   would you actually trust in production, and why not tighter or looser?
2. **Per-model latency percentiles** — rule: ___FILL_ME___. Should every
   model get the same tolerance multiplier, or should a frontier model
   reasonably get a looser one than a fast model? Justify either way.
3. **Drift monitoring** — rule: ___FILL_ME___. INC-3 took 23 days to catch
   partly because the *blended* regeneration-rate barely moved. What would
   you actually monitor to catch a topic-level shift like this sooner —
   segment an existing signal by topic/category, or add a dedicated
   distribution-comparison metric? Justify your choice.
4. **Quality-proxy signals (regeneration rate, thumbs-down, eval-sampling)**
   — rule: ___FILL_ME___. Given INC-4, should a single proxy signal ever be
   allowed to page on its own, or does your policy require agreement across
   at least two independent signals before treating a quality drop as real?
   Justify your choice using INC-4 as the test case.

## Part 3 — INC-4's hardest lesson: monitoring the monitor

INC-4 wasn't just a hallucination episode — it was a hallucination episode
where the one signal that should have caught it was *silently broken* by an
unrelated change (a UI redesign moved the regenerate button), and nobody
noticed the signal itself had gone quiet. Answer, in a few sentences each:

1. Is it enough to have a well-designed regeneration-rate alert, if nothing
   is watching whether the regenerate button itself is still easy to find
   and being used at a normal *baseline* rate (regardless of direction)?
   What would you add to catch a proxy signal that's been silently
   suppressed, not just one that's spiking?
2. Given that INC-4 was ultimately caught by a human manually reading
   transcripts, what does that suggest about how much weight your policy
   should put on periodic, low-volume manual review (separate from
   automated eval-sampling) as a distinct layer of the monitoring strategy
   — and what's a reasonable cadence for it that wouldn't have been
   swamped by day-to-day noise, but also wouldn't have taken 9 days?
