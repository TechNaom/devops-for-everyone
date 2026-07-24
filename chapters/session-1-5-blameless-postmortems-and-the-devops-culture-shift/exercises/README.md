# Exercise: Write a Blameless Postmortem

**Core path.** This is a writing exercise, not a coding one — postmortems are documents, not scripts, and the skill this session builds is document discipline, not syntax.

## Files

- [`incident-scenario.md`](incident-scenario.md) — the incident you're writing the postmortem for. Read it in full before you start.
- [`postmortem-template.md`](postmortem-template.md) — the blank template you'll fill in. It has the same five sections covered in the lesson: Summary, Timeline, Root Cause Analysis, Contributing Factors, and Action Items.

## What to do

1. Read `incident-scenario.md` carefully. It's deliberately dense with detail — there's a specific technical trigger, a specific process gap, and a specific monitoring blind spot all packed into two paragraphs. Your job is to pull those apart into the right sections rather than compress them back into one vague narrative.
2. Copy `postmortem-template.md` and fill it in for this incident:
   - **Timeline** — reconstruct events in order with plausible timestamps. The scenario gives you enough sequencing detail ("no alert fired for the first 20 minutes," "the team only found out because customer support forwarded complaints") to build a real, specific timeline. Invent exact clock times if the scenario doesn't give them — a real timeline is specific, not vague.
   - **Root cause analysis** — explain the technical mechanism. Don't name a person. If you find yourself writing "the engineer should have..." anywhere in this section, that's a sign you've drifted from mechanism into blame — rewrite it as a description of what condition made the failure possible instead.
   - **Contributing factors** — this is the section most people under-write on a first attempt. The scenario contains at least three genuinely separate contributing factors (a config default that silently changed after a library upgrade, an index rebuild scheduled without traffic-awareness, and a monitoring check that was itself broken in a way that masked the real outage). Find and list all of them separately — don't collapse them into one story.
   - **Action items** — write at least three, each with a specific owner (invent a plausible role, e.g. "on-call lead" or a name) and a specific due date. An action item without both isn't a real action item.

## Checking your work

There's no automated grader for a writing exercise like this one. What matters:

- Does your **timeline** stay factual and free of judgment language?
- Does your **root cause** section explain mechanism, with zero individual names attached to fault?
- Do you have **more than one** contributing factor, each independently necessary (removing just one of them wouldn't necessarily have prevented the incident on its own)?
- Does every **action item** have both an owner and a due date?

Once you've made a genuine attempt, compare your postmortem against [`codebase/solutions/week-01/session-1.5/`](../../../solutions/week-01/session-1.5/) — a fully filled-in example for the same incident. Yours doesn't need to match it word for word; it needs to hit the same structural marks (factual timeline, mechanism-based root cause, plural contributing factors, owned and dated action items).
