# Branching + Repo Strategy Recommendation — Worksheet

Use this worksheet to structure your recommendation for the NorthPeak
Analytics scenario (see `scenario.md`). Fill in every section — a
one-line answer per section is too shallow; justify each call using the
specific facts given in the scenario, not generic best-practice language.

## 1. Branching model for the 5 product teams + platform team

- What model do you recommend, and why does it fit their stated
  deployment-frequency goal specifically?
- What discipline (CI, flags, PR size) would this team need to actually
  make it safe, given their current 2+ week feature-branch habit?

## 2. Branching model for the compliance module team

- Does the same model apply, or does the monthly regulated-release
  requirement change your answer? Why?
- How do you reconcile "everyone else moves fast" with "this team must
  move on a documented monthly cadence" without either forcing the
  compliance team into a workflow that violates their audit requirement,
  or forcing everyone else to slow down to match them?

## 3. Repository topology

- One repo, several, or a specific hybrid? Name exactly which
  teams/modules share a repo with which others, if not a single answer
  for everyone.
- Walk through how your topology choice affects the specific pain point
  described in the scenario: the platform team's shared data-processing
  library, depended on by 6 of 8 teams, with an API that's been too
  unstable for consumers to simply pin old versions.

## 4. Decision framework check

For each factor, state what the scenario's facts imply, and which
direction (monorepo/polyrepo, GitFlow/trunk-based) that factor pushes:

- **Team size/structure:**
- **Deployment frequency/independence needs:**
- **Cross-team dependency patterns:**

## 5. The trade-off you're accepting

Every recommendation has a real cost. Name the specific thing that gets
*harder* under your recommendation, and what concrete step you'd take to
manage that cost (not just "we'll be careful").
