# Scenario: NorthPeak Analytics

NorthPeak Analytics is a mid-size company (roughly 40 engineers across 8
teams) building a data-analytics SaaS product. They're currently on a
single shared repository using an informal, ad-hoc branching model, and
they've asked you, as the incoming architect, for a branching-model and
repository-topology recommendation.

## The facts

- **Team structure:** 8 teams — 5 "product" teams each owning a distinct
  customer-facing feature area (dashboards, alerting, billing, user
  management, integrations), 1 platform team owning shared infrastructure
  and a common data-processing library, 1 data-science team owning the
  analytics/ML pipeline, and 1 team owning a compliance-regulated
  reporting module that's audited quarterly by an external body.
- **Deployment frequency target:** the 5 product teams want to move to
  multiple deploys per day per team — leadership has explicitly cited
  DORA's elite-performer deployment-frequency benchmark as the goal.
- **Cross-team dependency pattern:** the platform team's shared
  data-processing library is a direct dependency of all 5 product teams
  and the data-science team (6 of 8 teams total). Changes to it
  historically require coordinating updates across most of those teams
  within the same week, because the library's API has been unstable
  enough that most consumers can't simply pin an old version indefinitely
  without missing bug fixes.
- **The compliance module is different:** it's maintained by a single
  team, has almost no other team depending on it, and by regulatory
  requirement can only ship on a reviewed, deliberate monthly schedule
  with a documented sign-off trail per release.
- **Current pain:** merges into the shared trunk regularly take half a
  day or more to resolve, feature branches commonly live 2+ weeks, and
  the compliance team is nervous about "everyone else's fast-moving
  changes" landing anywhere near their regulated code.

## Your task

Write a recommendation covering:

1. **Branching model** — GitFlow, trunk-based development, or some
   explicit hybrid — and specifically how the compliance module's
   monthly-release requirement should be handled given whatever you
   recommend for everyone else.
2. **Repository topology** — one monorepo, full polyrepo, or a specific
   hybrid (e.g., "platform library + product teams share a monorepo, but
   the compliance module lives in its own repo") — justified using the
   decision framework from the lesson (team size/structure, deployment
   frequency/independence needs, cross-team dependency patterns).
3. **The specific trade-off you're accepting** — no recommendation here
   is free; say plainly what gets harder under your recommendation and
   what you'd do to manage that cost.

Use the [`recommendation-template.md`](recommendation-template.md) worksheet
to structure your answer, then compare against the reference recommendation
in `solution.md` (downloadable from the project page) once you've made a
genuine attempt.
