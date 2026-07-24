# Reference Recommendation — NorthPeak Analytics

This is one reasonable, well-justified recommendation — not the only
correct answer. What matters is that your own recommendation reasons
explicitly from the scenario's facts using the decision framework, the
way this one does.

## 1. Branching model — product teams + platform team

**Recommendation: trunk-based development**, with short-lived branches
(target: under 2 days) and feature flags for anything not ready to be
user-visible.

This directly targets the stated goal (multiple deploys/day/team) — that
goal is structurally incompatible with GitFlow's release-branch cadence,
same as this chapter's worked CSV-export comparison. It also directly
attacks the current pain: half-day merge conflicts are a symptom of
weeks-long feature branches, and trunk-based development's small,
frequent merges are the mechanism that fixes that, not a side effect.
Required discipline given their current habits: a CI pipeline fast and
trusted enough that engineers don't route around it, an explicit
feature-flag registry (owner + retirement date per flag, so flags don't
accumulate silently), and a team norm capping PR size — probably
enforced initially by making "this PR is too big to review in one
sitting" a normal, expected review comment rather than a rare escalation.

## 2. Branching model — compliance module team

**Recommendation: keep this team on a GitFlow-like model**, not
trunk-based — deliberately different from the rest of the org.

The monthly regulated release with a documented sign-off trail is
exactly the case GitFlow fits well: a real, discrete release *event* that
benefits from a stabilization window and an audit-friendly paper trail
(a release branch's existence is itself evidence of a deliberate review
process). Forcing this team onto trunk-based development wouldn't serve
the stated goal — the goal here is compliance, not deployment frequency —
and forcing everyone else to slow down to a monthly cadence to "stay
consistent" would sacrifice the product teams' actual goal for a
consistency that isn't actually required. The reconciliation: different
teams can run different branching models where their actual
constraints differ that much — "one track, layered by depth" doesn't
mean "one process for every team regardless of what they're optimizing
for." The compliance team's release-branch stabilization work never
needs to touch the product teams' trunk at all, because of the
repository split described next.

## 3. Repository topology

**Recommendation: a hybrid.** The platform team's shared library and the
5 product teams (plus the data-science team as a consumer) live in one
monorepo. The compliance module, having almost no other team depending on
it and a fundamentally different release process, lives in its own
separate repository.

This directly targets the platform-library pain point: an unstable
shared API with 6 dependent teams who can't just pin old versions is the
textbook case for atomic cross-project commits — a monorepo lets the
platform team change the library and update all consuming call sites in
one reviewed, tested, merged commit, instead of publishing a version and
opening (and waiting on) up to 6 separate cross-repo PRs every time the
API shifts. That coordination cost is precisely what's currently causing
friction, and it would get worse, not better, under a full polyrepo split.
The compliance module gets no benefit from being in that monorepo (no
real dependency relationship to protect) and a real cost from being in
it (its access-control and audit-trail requirements are cleaner to
enforce on an isolated repo with its own protected-branch rules) — so it
stays separate.

## 4. Decision framework check

- **Team size/structure:** 8 teams, but with real asymmetry — 6 of them
  share a genuine, tight dependency (the platform library), while the
  compliance team is structurally isolated. This pushes toward "shared
  repo for the connected 6, separate repo for the isolated one," not a
  single uniform answer for all 8.
- **Deployment frequency/independence needs:** the 5 product teams want
  high, independent-feeling deploy frequency, which trunk-based
  development delivers even inside a shared monorepo (deploy frequency is
  a branching-model property, not strictly a repo-topology one) — while
  the compliance team explicitly needs a slow, deliberate, independent
  cadence, which argues for topological separation so its release process
  is never coupled to anyone else's CI or merge queue.
- **Cross-team dependency patterns:** this is the deciding factor here —
  wide, frequent, unstable-API fan-out (platform library to 6 teams)
  strongly favors a monorepo; near-zero cross-team dependency (compliance
  module) means there's no monorepo benefit to capture, so the default
  (separate) wins on simplicity and audit-boundary cleanliness.

## 5. The trade-off being accepted

Bringing 6 of 8 teams into one monorepo means CI scaling becomes a real,
ongoing engineering investment, not a one-time setup cost — as the number
of product teams and their code grows, running the full test suite on
every commit will stop being feasible, mirroring the challenge
organizations running large real-world monorepos (Google's being the
most-cited example) have had to solve with custom, fine-grained build and
test-selection tooling. Concretely: NorthPeak should budget for path-based
CI scoping (only rebuild/retest what a given commit's dependency graph
actually touches) well before that pain becomes acute, rather than
waiting until CI runtimes are already a daily complaint.
