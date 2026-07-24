# Postmortem: The Cross-Team Rate-Limit Incident

**Date of incident:** 2026-06-09 · **Duration:** 2h 10min (10:05–12:15 UTC) · **Severity:** SEV-2 · **Teams involved:** Platform, Partner Integrations, Inventory

## Summary

For just over two hours, roughly 15% of authenticated API requests across the mobile app, partner API, and internal admin tools received `429 Too Many Requests` errors, despite normal overall traffic. The trigger was a retry-storm from the Partner Integrations service consuming a shared API key's rate-limit budget at the gateway layer, itself set off by an unrelated, already-known latency issue in Inventory's service. Platform, Partner Integrations, and Inventory each held one piece of the true chain of events; none of them individually had visibility into the whole interaction before the incident review assembled it.

## Timeline

- **09:40** — Inventory's service begins running with slightly elevated latency on a subset of requests, due to a previously known, lower-severity issue Inventory was already tracking internally and had not flagged as customer-impacting.
- **10:05** — Partner Integrations' service, calling Inventory downstream, begins hitting Inventory's elevated latency at meaningful volume for the first time that day, triggering its (two-day-old) automatic retry-with-backoff logic for a class of errors that previously failed fast.
- **10:06–12:05** — Partner Integrations' retry logic drives its outbound request volume to the shared API gateway to roughly 4x normal, consuming a large share of its API key's rate-limit budget under Platform's shared rate-limiting layer (rolled out three weeks earlier, replacing per-service limits).
- **10:12** — Mobile app and internal admin-tools requests, which share an infrastructure path with partner traffic at the gateway layer, begin receiving `429` responses as collateral rate-limiting, despite no change in their own traffic.
- **10:15** — Platform's on-call is paged for elevated 429 rates; initial investigation suspects a partner-side traffic anomaly, since Partner Integrations' API key is the one consuming the most budget.
- **10:24** — Partner Integrations is looped in; their own dashboards show normal-looking request patterns from their perspective (a 4x increase in *outbound* calls to Inventory doesn't show up on the dashboard they were checking, which tracks *inbound* partner traffic, not their own downstream retry volume) — they initially suspect the shared rate limiter is simply misconfigured.
- **11:50** — Someone on the incident call asks Partner Integrations directly what changed in the last few days; the retry-logic change from two days earlier is mentioned for the first time.
- **12:00** — Inventory is looped in for the first time, and reveals the known latency issue — not previously visible to either Platform or Partner Integrations, because it had been logged only in Inventory's internal tracker with a severity level that didn't trigger any cross-team notification.
- **12:15** — Partner Integrations manually disables the new retry logic as a mitigation; 429 rates return to baseline within minutes.

## Root Cause Analysis

The mechanism was a three-system interaction, not a single-service failure: Inventory's known latency issue increased response times for a subset of downstream calls; Partner Integrations' new retry-with-backoff logic (shipped two days earlier) responded to that latency by multiplying its own outbound request volume roughly 4x; and Platform's shared rate-limiting layer, introduced three weeks earlier, applied a single conservative default budget per API key without per-surface isolation, so Partner Integrations' retry storm exhausted enough shared budget to collaterally rate-limit unrelated mobile and admin-tools traffic that happened to share the same gateway path. No single one of these three systems was misbehaving in isolation — each behaved exactly as designed given what it could see; the incident existed entirely in the interaction between the three.

## Contributing Factors

1. **Inventory's known latency issue was never flagged as customer-impacting or shared cross-team.** (Owning team: Inventory) — a lower-severity internal issue with no visibility outside the team that logged it.
2. **Partner Integrations' new retry logic had no volume cap or circuit breaker**, so a moderate upstream slowdown translated directly into a large multiplier on outbound request volume with no safety ceiling. (Owning team: Partner Integrations)
3. **Platform's shared rate-limiting rollout used a single default budget per API key with no isolation between unrelated traffic sharing a gateway path**, so one service's retry storm could collaterally throttle two unrelated surfaces. (Owning team: Platform)
4. **The rate-limit migration's plan to raise per-team limits on request was only documented internally on Platform's wiki, never proactively communicated to the teams it affected**, so no team knew to ask for a higher limit or understood the new failure mode the shared layer introduced. (Owning team: Platform)

Each of these four is independently necessary: removing any one alone (Inventory flagging its issue, Partner Integrations capping retries, or Platform isolating traffic paths) would likely have prevented or substantially reduced this specific incident, but each represents a real, separate gap that could combine with a *different* triggering event in the future if left unaddressed.

## Action Items

| Action | Owning team | Owner | Due date |
|---|---|---|---|
| Add a hard retry-volume ceiling and circuit breaker to the downstream retry logic | Partner Integrations | Alex R. | 2026-06-23 |
| Add per-surface traffic isolation to the shared rate limiter so one API key's spike can't collaterally throttle unrelated surfaces | Platform | Jordan M. | 2026-07-07 |
| Establish a lightweight cross-team notification for any internally-tracked latency/error issue above a defined threshold, even if not yet customer-impacting | Inventory (process owner), adopted org-wide | Sam O. | 2026-06-30 |
| Proactively communicate the shared rate-limiter's default-budget model and the request-for-increase process to every consuming team, not just document it internally | Platform | Jordan M. | 2026-06-16 |

## Cross-Team Accountability Notes

**What each team could and couldn't see.** Platform could see aggregate rate-limit consumption per API key, but had no visibility into *why* Partner Integrations' outbound volume had changed — that context lived entirely inside Partner Integrations' own deploy history. Partner Integrations could see their inbound partner traffic looked normal, but their own dashboard didn't surface their outbound retry volume to Inventory prominently enough to self-diagnose quickly. Inventory could see its own latency issue but had no way of knowing it was about to interact badly with a retry-logic change on a team it doesn't work with day to day, because that change was never visible to them. None of the three teams acted unreasonably given what they could see — the actual root cause is that **no one had a view spanning all three systems**, not that any one team was slow or careless.

**Running the review without collapsing into blame.** With three teams in the room, the specific risk is each team quietly angling to demonstrate "it wasn't primarily us," since that instinct already showed up live during the incident (Platform suspecting a partner anomaly, Partner Integrations suspecting a misconfigured limiter). The facilitator's job in a multi-team review is to state the ground rule explicitly and early — every team's action in this timeline was locally reasonable given its own visibility, and the review's only goal is finding the shared blind spot, not ranking whose system "started it." Concretely: build the merged timeline collaboratively, in the room, with all three teams contributing simultaneously (not have each team submit a private write-up first, which invites each one to pre-frame its own role defensively) — and explicitly ask each team, in turn, "what could you not see here that another team could," rather than "what did you do wrong."

**Who's best positioned to close the real gap.** The single highest-leverage fix here isn't owned by whichever team's system happened to be the most visible trigger (Partner Integrations) — it's the cross-team notification gap Inventory's action item addresses, since it's the one condition that, if closed, would give *every* team early visibility into exactly this class of interaction the next time it starts to form, regardless of which two systems are involved. Assigning that as Inventory's action item isn't assigning them blame for this incident — it's recognizing they're the team that discovered the pattern (an internally-tracked issue with cross-team blast radius) and are best positioned to define what "worth flagging" should mean going forward.
