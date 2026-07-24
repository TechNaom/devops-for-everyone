# Postmortem: [Incident Title]

**Date of incident:** [YYYY-MM-DD] · **Duration:** [start–end, with total elapsed time] · **Severity:** [SEV-1 / SEV-2 / SEV-3] · **Teams involved:** [list every team with a piece of the timeline]

## Summary

_What broke, for how long, which surfaces/users were affected, and the business impact. Name every team involved neutrally, as participants in the timeline — not as parties under investigation._

## Timeline

_A single, unified, factual, timestamped reconstruction — merged across every team's logs and chat transcripts into one timeline, not one timeline per team. A cross-team incident is not adequately documented as three separate single-team accounts stapled together; part of the discipline here is building the one true merged sequence._

- **[time]** — [event] — [which team's system/action]
- **[time]** — [event] — [which team's system/action]

## Root Cause Analysis

_The technical/process mechanism connecting the systems across team boundaries. A cross-team root cause almost always involves an interaction between systems that no single team could see in full on its own — name that interaction explicitly, rather than assigning the root cause to whichever team's system happened to be the most visible trigger._

## Contributing Factors

_List every independently necessary condition, explicitly noting which team owns each one. This is not the same as assigning blame — it's identifying which team is best positioned to actually fix each condition, which is a different question than "whose fault was this."_

1. _[Contributing factor 1 — owning team/system]_
2. _[Contributing factor 2 — owning team/system]_
3. _[Contributing factor 3 — owning team/system]_
4. _[Contributing factor 4 — owning team/system]_

## Action Items

_Every item needs an owner (a specific team AND a specific person on that team) and a due date. Cross-team incidents are exactly where action items most often silently die, because "someone on another team will handle it" has no accountability behind it — be explicit._

| Action | Owning team | Owner | Due date |
|---|---|---|---|
| | | | |
| | | | |

## Cross-Team Accountability Notes

_This section has no equivalent in a single-team postmortem, and it's the part of this exercise that matters most. Address, in writing, all of the following:_

- _Each team involved made locally reasonable decisions given what it could see. State specifically what each team could and couldn't see about the others' systems at the time — this is usually the actual root cause of a cross-team incident: no one team had visibility into the full interaction, not that any one team acted unreasonably._
- _Explain how you would run the cross-team review itself without it collapsing into blame — specifically, what would you do differently facilitating a review with three teams in the room (where each team has some incentive to look less at fault than the others) compared to a single-team review?_
- _Identify what shared visibility gap, if closed, would have let at least one of the three teams catch this before it became customer-impacting — and which team is actually best positioned to own closing that gap, even if it isn't the team whose system triggered the incident._
