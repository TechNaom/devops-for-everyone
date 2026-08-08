# M3 Build Worksheet

Fill in every `___FILL_ME___` below with your own build's actual
details. Compare against `m3-build-solution.md` once you've made a
genuine attempt.

## Part 1 — Observability

1. **What freshness metric does your capstone expose**, and what's the
   actual cadence of the process that updates it (so you can justify a
   threshold, not copy meridian-health's 26 hours blindly):
   ___FILL_ME___
2. **What alert did you actually wire to it**, and where does it route
   (who gets paged, or is this a capstone-scale "logs to a dashboard I
   check" stand-in): ___FILL_ME___

## Part 2 — Security

1. **Where are your secrets stored**, and confirm none are hardcoded or
   committed anywhere in your repo (check this literally — grep your
   repo for anything that looks like a key): ___FILL_ME___
2. **Describe the adversarial test you ran against your tool-use
   enforcement** (if your capstone has one) and what actually happened:
   ___FILL_ME___

## Part 3 — Cost attribution

1. **Run your own version of the attribution check** against a sample
   usage log. What was your attribution rate on the first attempt?
   ___FILL_ME___
2. **If it wasn't 100%, trace the gap to its source** (not just note
   that it exists) — what request path lacks a per-request identity, and
   what's the fix at the source: ___FILL_ME___

## Part 4 — Pressure-testing M3

1. **What would you need to change if your capstone's traffic doubled**
   — does your freshness threshold, your alert routing, or your
   attribution tagging quietly assume today's scale: ___FILL_ME___
2. **What's the wave-9 version of M3** — the version where "observability"
   means a dashboard nobody looks at, "security" means an unverified
   assumption, and "cost attribution" means a report with an "unknown"
   bucket everyone's stopped noticing: ___FILL_ME___
