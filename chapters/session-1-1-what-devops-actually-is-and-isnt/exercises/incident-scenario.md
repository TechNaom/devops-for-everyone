# Incident Scenario: The Checkout Timeout Cascade

**Company:** a mid-sized e-commerce platform, ~120 engineers across 14 teams.
**Team involved:** Checkout Team (4 engineers).

## Timeline

- **Monday, 9:00 a.m.** — The Checkout Team merges a new "express reorder" feature: a one-click button that lets a returning customer instantly re-order their last purchase. It calls the existing Inventory Service to confirm stock before completing the order.
- **Monday, 10:00 a.m.–Friday** — The feature is tested against the staging environment all week. Staging uses a fixed, small dataset and receives synthetic test traffic at roughly 20 requests/minute. All tests pass. QA signs off Friday afternoon.
- **Monday (the following week), 8:00 a.m.** — The feature is deployed to production and enabled for 100% of users at once, timed to a marketing email blast announcing "one-click reordering" that goes out at the same time.
- **8:04 a.m.** — Production traffic to the express-reorder button spikes to roughly 15x staging's test load, driven by the email blast. The Inventory Service, which was sized for its existing call volume, starts responding slowly under the new load.
- **8:06 a.m.** — The Checkout Team's code includes a retry policy (3 retries, no backoff delay) for any Inventory Service call that times out. As Inventory Service slows down, checkout's retries multiply the request volume hitting it further.
- **8:11 a.m.** — Inventory Service becomes fully unresponsive under the retry load. This breaks checkout for *all* customers, not just express-reorder users, because the standard checkout flow also depends on Inventory Service.
- **8:19 a.m.** — An on-call engineer from the Platform team (not Checkout, not Inventory) notices a spike in overall error rate on a company-wide dashboard and pages both the Checkout and Inventory on-call engineers.
- **8:34 a.m.** — The Checkout Team disables the express-reorder feature flag. Inventory Service recovers over the following 10 minutes as retry pressure subsides.
- **Total impact:** ~30 minutes of full checkout outage, ~26 minutes of degraded checkout for all customers before that.

## Additional facts, gathered after the fact

- The Inventory Service team was not consulted during the design or code review of the express-reorder feature — Checkout considered it "just another call to an existing internal API."
- Inventory Service had no circuit breaker or rate limiting protecting it from a single caller's retry storm.
- The marketing team's email send time was scheduled independently of the engineering deploy calendar; nobody on Checkout knew the traffic spike was coming, and nobody on Inventory knew the deploy was happening.
- Staging's traffic generator has not been updated to reflect real production traffic patterns in over a year.
- This is the second incident in five months involving the retry behavior of a service calling Inventory Service. The first one (a different team, a different feature) was resolved by manually adding backoff logic to that one caller; no broader fix was made to Inventory Service itself or to a shared retry-policy standard.
