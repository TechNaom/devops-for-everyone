# Exercise — Session 1.4: The ML/AI Lifecycle vs. the Software Lifecycle

## Drift Detector

**Goal:** Make "drift" a concrete, measurable thing instead of an abstract idea. You'll compute a basic drift signal between a baseline dataset (what a system was evaluated against) and a "current" dataset (a sample of what it's actually seeing in production now), and flag when that signal crosses a threshold.

### Instructions

1. Open `starter.py`
2. Fill in the four TODOs:
   - `average_word_length(tickets)` — average number of words per ticket
   - `keyword_frequency(tickets, keywords)` — fraction of tickets containing at least one watched keyword
   - `compute_drift_signal(baseline, current, keywords)` — combine a length-shift signal and a keyword-shift signal into one dict
   - `flag_drift(signal, threshold)` — return whether the combined signal crosses the threshold
3. Run it: `python starter.py` (no API key needed, no third-party libraries — pure Python standard library, runs completely offline)

### What "done well" looks like

Your `compute_drift_signal` should produce a `combined_signal` that's clearly low (well under the 0.3 threshold) if you test it with two copies of the same dataset, and clearly high if you test it with the provided `BASELINE_TICKETS`/`CURRENT_TICKETS` — which represent a real support-triage system three months after a product change (new pricing tiers, a shortened refund window) that nobody told the system about. The point isn't a "correct" precise number — it's that the signal moves in the right direction and by a believable amount when the underlying data genuinely shifts.

### Free/open path

Entirely offline — no API calls, no keys, nothing to sign up for. This is a pure statistics-on-strings exercise you can run anywhere Python 3 is installed.

### Optional stretch goal

Try swapping in your own baseline/current ticket lists based on a domain you know (support tickets, product reviews, search queries) and see whether the detector still makes sense on data you wrote yourself.

## Solution

See `codebase/solutions/week-01/session-1.4/` for a complete, runnable reference implementation.
