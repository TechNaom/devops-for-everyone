# Postmortem: The Friday Afternoon Search Outage

**Date of incident:** 2026-05-15 · **Duration:** 35 minutes (14:47–15:22 UTC) · **Severity:** SEV-2

## Summary

For 35 minutes on a Friday afternoon, the product search endpoint returned empty results for approximately 60% of queries, following a weekly search-index rebuild that cut production traffic over to a cold, unwarmed replacement index. The outage coincided with a traffic spike from a marketing email send, increasing the number of affected users. No automated alert fired; the team learned of the outage from customer support forwarding complaints roughly 20 minutes in. No data was lost or corrupted — this was an availability/correctness-of-results incident, not a data-integrity incident.

## Timeline

- **13:50** — A marketing email campaign sends to the full customer list, beginning an elevated traffic period on the site, including search.
- **14:47** — The weekly search-index rebuild job runs on its normal cron schedule, as it has every Friday for months without incident.
- **14:48** — The rebuild job completes building the replacement index and proceeds to its warm-up step. The warm-up step reads a config key to decide whether to run a warming query before cutover; this key's name changed silently three weeks earlier during a client-library upgrade, and the rebuild job's config was never updated to match. The step reads an unset value, interprets it as "off," and skips warming entirely.
- **14:49** — The rebuild job cuts production search traffic over to the new, cold index.
- **14:49–15:07** — Search queries against the new index return empty or near-empty result sets for a large share of traffic. The synthetic monitoring check that continuously exercises the search endpoint is itself serving a cached response from a CDN layer positioned in front of the check, so it continues reporting "healthy" throughout this entire window — it never actually reaches the real search backend during the incident.
- **15:07** — The first customer support ticket referencing "search isn't showing any results" is filed.
- **15:09** — A second and third similar ticket arrive within two minutes; the support lead escalates directly to the on-call engineer via chat, since no automated page has fired.
- **15:11** — On-call engineer begins investigating. Dashboards built around the synthetic check show no anomaly, so the engineer starts by checking recent deploys, and initially finds nothing unusual there.
- **15:16** — On-call engineer checks the separate index-rebuild job logs (not surfaced on the main on-call dashboard) and finds the rebuild completed seven minutes before the first complaint, with a warning-level log line noting the warm-up step was skipped — a warning that was logged but never routed to an alert.
- **15:19** — On-call engineer manually triggers a cutover back to the previous, still-warm index.
- **15:22** — Search results return to normal; support confirms no further complaints in the following 10 minutes.

## Root Cause Analysis

The proximate technical cause was a cutover to a cold search index with no warm-up query run beforehand, which produced empty or thin result sets for queries the new index hadn't yet loaded into its working set. This happened because the rebuild job's warm-up step depended on a config key whose name had been silently changed by a client-library upgrade three weeks earlier, and no part of the upgrade process cross-checked the rebuild job's configuration against the new library's expected key names. The rebuild job itself had no explicit validation step confirming warm-up actually ran before proceeding to cutover — it logged a warning and continued, rather than treating a skipped warm-up as a condition serious enough to halt and alert on.

## Contributing Factors

1. **A silent, breaking config-key rename during a routine library upgrade.** The client-library upgrade three weeks prior changed the config key the warm-up step reads, with no deprecation warning, no failing check, and no cross-reference against the search-rebuild job's own configuration — the rename was invisible until the exact moment it mattered.
2. **The rebuild job treats a skipped warm-up as a soft warning, not a hard stop.** A missed warm-up step is not cosmetic — it directly determines whether the new index can serve real traffic correctly. The job's design (log a warning, proceed anyway) meant a serious precondition failure produced no operational signal strong enough to catch attention before cutover.
3. **The synthetic monitoring check was serving a cached response, not really exercising search.** This is independently necessary: even with the warm-up skipped and a cold cutover happening, a monitoring check that actually reached the real backend would likely have caught the empty-result condition within a minute or two, rather than 20 minutes elapsing before support forwarded the first complaint.
4. **The rebuild job ran during a traffic spike from an unrelated marketing send.** The job's schedule has no awareness of concurrent high-traffic events; the incident's severity (a larger share of users affected, since more of them were searching at once) was amplified by this timing coincidence, even though the underlying bug would eventually have surfaced on any given Friday.

Removing any single one of these four would have reduced the incident's likelihood or severity, but not fully prevented every future version of it: fixing only the monitoring check (factor 3) would still leave a cold-cutover bug waiting to recur; fixing only the config-key issue (factor 1) doesn't address the fact that the rebuild job has no hard-stop safeguard for a skipped warm-up in general (factor 2), for any future reason a warm-up might fail. All four needed to be true simultaneously for this specific incident to unfold exactly as it did.

## Action Items

| Action | Owner | Due date |
|---|---|---|
| Change the index-rebuild job to hard-fail and halt cutover (instead of warning and proceeding) if the warm-up step does not confirm it ran successfully | Search Platform lead | 2026-05-29 |
| Add an automated check, run as part of any client-library upgrade, that diffs expected config keys against keys actually read by dependent jobs | Platform Tooling lead | 2026-06-05 |
| Rebuild the synthetic search monitoring check to bypass the CDN cache layer and hit the live backend directly on every run | Observability lead | 2026-05-22 |
| Add traffic-awareness to the index-rebuild job's schedule, deferring the rebuild if a known high-traffic campaign is active | Search Platform lead | 2026-06-12 |

No individual is named anywhere above as a cause of this incident. Every name that appears is attached to a forward-looking action item.

---

### Why this is a strong reference example

Compare this against your own attempt using the checklist in the exercise README:

- The **timeline** stays mechanical and factual throughout — even the moment the on-call engineer initially checks the wrong thing (recent deploys) is recorded neutrally, as a fact about how the investigation proceeded, not as a criticism of the engineer's judgment.
- The **root cause** section never names a person, and it explains a mechanism with two linked technical conditions (a config rename, and a soft-warning rebuild job) rather than a single tidy cause.
- There are **four** contributing factors, not one, and the closing paragraph explicitly argues why each one was independently necessary — that argument is what separates a real contributing-factors section from a bullet list that's secretly just restating the root cause four different ways.
- Every **action item** has a specific owner (a role, which is an acceptable stand-in for a name in a real organization) and a specific due date — none of them say "the team" or "soon."
