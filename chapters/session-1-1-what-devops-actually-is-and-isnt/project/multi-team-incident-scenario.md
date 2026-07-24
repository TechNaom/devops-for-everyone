# Pro-Path Scenario: The Reporting Pipeline Outage

**Company:** the same ~120-engineer e-commerce platform from the Core exercise.
**Teams involved:** Data Platform Team, Checkout Team, Inventory Service Team, and the Finance/Reporting Team (four teams this time, not one).

## Background

The company's nightly financial reporting pipeline depends on an events stream
published by the Checkout Team (every completed order) and the Inventory
Service Team (every stock adjustment). The Data Platform Team owns the
pipeline infrastructure that ingests both streams and produces the next
morning's finance reports. The Finance/Reporting Team consumes the finished
reports and does not write any code in this pipeline at all — they are purely
downstream consumers, several steps removed from any of the three engineering
teams.

## Timeline

- **Six weeks ago** — The Checkout Team (see the Core exercise's incident)
  added a feature flag and rollback path for the express-reorder feature, as a
  follow-up from that earlier incident. As part of that work, they *also*
  changed the internal event schema for a completed-order event, adding two
  new optional fields. They updated their own consumers but did not
  circulate the schema change to other teams, since it was "just adding
  optional fields" and their own tests passed.
- **This week, Monday night** — The nightly reporting pipeline run silently
  drops roughly 8% of order events, because the Data Platform Team's ingestion
  code uses a strict schema validator that rejects events containing unknown
  fields (a conservative choice made years ago to catch bad data early — a
  reasonable decision in isolation, at the time it was made).
- **Tuesday morning** — Finance opens the daily revenue report and notices the
  number looks about 8% low compared to their own independent estimate from a
  different system. They spend most of the morning trying to determine
  whether this is a real reporting bug or their own estimate is wrong, because
  they have no visibility into the pipeline's internals and no alert had
  fired anywhere.
- **Tuesday, 1:00 p.m.** — Finance escalates to the Data Platform Team, who
  begins investigating. It takes until **Wednesday, 10:00 a.m.** — over 24
  hours after the first bad report — to trace the dropped events back to the
  six-week-old schema change, because nobody on Data Platform knew a schema
  change had happened, and the validator's rejection logs were not connected
  to any alert; they were just silently incrementing a rejected-events counter
  nobody was watching.
- **Wednesday, 11:00 a.m.** — The Data Platform Team adds the new optional
  fields to their schema allowlist and reprocesses the missing data. The
  Checkout Team and Inventory Service Team are only looped in *after* the root
  cause is found, not during the investigation, because nobody initially knew
  which upstream team's change was responsible.

## Additional facts

- There is no shared event-schema registry or change-notification process
  across teams that publish to or consume from the internal event streams —
  each team currently manages its own producer/consumer contracts informally.
- The Data Platform Team's rejected-events counter has existed for over a
  year, but was set up as a passive metric with no alert threshold, because
  "it's usually zero anyway."
- Finance has asked, in the past, for a way to independently verify report
  accuracy day to day, but this was deprioritized because no engineering team
  considered it clearly their responsibility to build.
- This is the first cross-team incident of this kind, but several engineers
  privately mention that "everyone knows" schema changes to internal events
  aren't formally communicated anywhere — this was an accepted, unaddressed
  risk before this incident made it visible.
