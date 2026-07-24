# Exercise: Blameless Postmortem Worksheet

**Session:** 1.1 — What DevOps Actually Is (and Isn't)
**Format:** Written analysis (no code) — ~20–30 minutes
**Files:** `postmortem-worksheet-template.md` (fill this in), `incident-scenario.md` (the scenario to analyze)

---

## Why this exercise, and why no code

This session is about a cultural and organizational framework — the Three Ways — not a tool or a script. The most honest way to practice applying Flow, Feedback, and Continual Learning is the same way a real engineer would first encounter them: writing a postmortem for an incident. Forcing this into a Python exercise would just be decoration; a real DevOps engineer's actual first hands-on encounter with these ideas is almost always in a postmortem meeting or document, not a script.

## The task

1. Read `incident-scenario.md` — a realistic (fictional, but plausible) description of a production incident: a single-team feature deployment that broke under real traffic.
2. Open `postmortem-worksheet-template.md` and fill in every section. The template is structured around the Three Ways deliberately — you are not just describing what happened, you're diagnosing *which* of Flow, Feedback, or Continual Learning broke down, and where.
3. Write real, specific answers. "Ops wasn't looped in early enough" is a start; "there was no shared dashboard showing inventory-service health to the checkout team before this incident, so nobody outside inventory had any signal the dependency was near its capacity limit" is the level of specificity this worksheet is asking for.

## What "done" looks like

Your filled-in worksheet should, at minimum:

- Identify the immediate trigger of the incident (what technically happened) *separately* from the systemic contributing factors (what allowed it to happen) — conflating these two is the most common mistake in a first attempt at a postmortem.
- Map at least one concrete breakdown to each of the Three Ways — Flow, Feedback, and Continual Learning — rather than lumping everything under one heading.
- Propose at least three concrete, actionable follow-up items — not "communicate better," but something specific enough that you could tell, weeks later, whether it actually got done (e.g., "add a load test to the CI pipeline gating merges to the checkout service" is checkable; "improve testing practices" is not).
- Avoid naming or blaming any individual in the scenario. If a sentence in your draft could be rewritten as "so-and-so should have..." about a specific person, rewrite it to describe the systemic gap that let the mistake matter as much as it did.

## Checking your work

There's no automated grader for a written exercise like this one. Once you've made a genuine attempt, compare your filled-in worksheet against the reference response in [`codebase/solutions/week-01/session-1.1/`](../../../solutions/week-01/session-1.1/). Your specific wording will (and should) differ — what matters is whether you identified comparable systemic gaps across all three of the Ways, and whether your follow-up items are concrete enough to be checkable.

## Pro path

If you want the harder version of this exercise — a multi-team incident where the failure crosses three teams instead of one, and you have to identify where Flow, Feedback, and Continual Learning broke down *per team*, plus what an architect-level (not single-team) fix looks like — see this session's project: [`chapters/session-1-1-what-devops-actually-is-and-isnt/project/`](../../../../chapters/session-1-1-what-devops-actually-is-and-isnt/project/).
