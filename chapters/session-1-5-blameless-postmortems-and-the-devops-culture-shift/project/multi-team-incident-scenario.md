# Pro-Path Incident Scenario: The Cross-Team Rate-Limit Incident

For just over two hours, roughly 15% of authenticated API requests across three
different product surfaces (mobile app, partner API, and internal admin tools)
received `429 Too Many Requests` errors, even though overall traffic was
completely normal for a Tuesday. The trigger was a genuinely cross-team chain of
events, and no single team's postmortem-in-isolation would have caught the whole
picture:

The **Platform team** had, three weeks earlier, rolled out a new shared
rate-limiting layer in front of all internal APIs, replacing a set of
per-service limits that individual teams used to configure themselves. As part
of that migration, Platform set a single default limit per API key, intended as
a conservative starting point, with an explicit plan (documented in an internal
wiki page, never directly communicated to the teams affected) to raise limits
on request from any team that needed more headroom.

The **Partner Integrations team** had, independently and on their own schedule,
shipped a change two days before the incident that changed how their service
retries failed downstream calls — a well-intentioned reliability improvement
that added automatic retries with backoff for a class of errors that used to
fail fast. Under one specific, moderately rare upstream latency pattern (a
downstream inventory service running slightly slower than usual, itself due to
an unrelated, lower-severity issue the **Inventory team** was already tracking
separately and had not flagged as customer-impacting), the new retry logic
caused the Partner Integrations service to send roughly 4x its normal request
volume to the shared API gateway for about two hours, consuming enough of its
API key's rate-limit budget that legitimate requests from the mobile app and
admin tools — which happened to share infrastructure paths with the partner
traffic at the gateway layer — started getting rate-limited as collateral
damage, even though neither of those two surfaces had done anything differently
that day.

Three teams (Platform, Partner Integrations, Inventory) each held a piece of
the truth, and each team's first instinct, in the incident channel, was to
point at what looked like a plausible trigger from *another* team's system
before anyone had assembled the full cross-team timeline. Platform initially
suspected a partner-side traffic anomaly; Partner Integrations initially
suspected the new shared rate limiter was simply misconfigured; nobody
initially connected the incident to Inventory's known, lower-severity latency
issue, because it hadn't been flagged anywhere Partner Integrations or
Platform would have seen it.

Use this scenario to write a full postmortem using
`multi-team-postmortem-template.md`, and pay particular attention to the
**Cross-Team Accountability Notes** section — the part of this exercise that
doesn't have an equivalent in the Core-path exercise.
