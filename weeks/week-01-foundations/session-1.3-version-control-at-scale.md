
# Session 1.3: Version Control at Scale

**Week:** 1 — Foundations & DevOps Culture
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Every developer has an opinion about branching strategies, and most of those opinions were formed by whatever their first team happened to do. That's a problem, because a branching model isn't a matter of taste — it's an organizational-design decision wearing a Git costume. The model a team picks determines how often engineers integrate their work with everyone else's, how long a piece of code sits unmerged and drifting from reality, and how painful the eventual merge is when it finally happens.

Session 1.1 introduced the Three Ways of DevOps, and the First Way — Flow, the smooth left-to-right movement of work from development to production — is exactly what's at stake here. A branching strategy that keeps code isolated for weeks is, structurally, a Flow problem, no matter how good the individual commits are. This chapter works through two branching models (GitFlow and trunk-based development) and two repository topologies (monorepo and polyrepo), because both decisions shape the same underlying thing: how much friction exists between "I wrote code" and "that code is live, integrated, and trustworthy."

None of this is abstract. By the end of this chapter you'll be able to trace the same feature through both branching models step by step, and you'll have a real framework for deciding which of these choices fits a given team — not "it depends," but the specific factors that make it depend.

---

## Part 1: Version Control Strategy Is an Organizational Decision

### It looks like a tooling choice. It isn't.

It's tempting to think of "which branching model should we use" as roughly the same category of decision as "tabs or spaces" — a style preference that a team settles once in an onboarding doc and mostly forgets about. That framing misses what's actually happening. A branching model encodes an answer to a much bigger question: **how does this team want change to enter the shared codebase?**

Every branching decision is really three decisions bundled together:

- **Integration frequency** — how often does an individual's work get merged into the code everyone else builds on top of? Daily? Weekly? Only at the end of a two-week sprint?
- **Batch size** — how much work accumulates in one branch before it merges? A single small commit, or three weeks of a team's combined effort?
- **Isolation duration** — how long does code live disconnected from the branch that actually ships, silently going stale as everyone else keeps moving?

These three numbers are correlated, and they compound. A model that encourages long-lived branches doesn't just create "some merge pain" — it creates merge pain that grows faster than linearly, because the longer two branches diverge, the more surface area exists for a conflicting change to land on both sides. Two engineers editing the same file for two days apart is an annoyance. Two engineers editing the same file after each has spent three weeks on a feature branch, during which the trunk has moved forward with dozens of other people's changes, is often a multi-hour reconciliation project — and worse, one where nobody fully remembers *why* either side made the changes it made.

### Why this is a people problem before it's a tools problem

This is the organizational-design part: a branching model shapes behavior. If a team's process makes integrating early feel expensive or scary (a rigid release-branch gate, a code review queue that takes a week, a CI pipeline nobody trusts), engineers rationally respond by avoiding integration — batching more work into fewer, bigger merges, because that at least means the pain happens less often. But less-frequent, bigger merges is *precisely the thing that makes each merge more painful*, which reinforces the avoidance next time. That's a vicious cycle, and it doesn't get fixed by telling people to "just merge more often" — it gets fixed by choosing a model and supporting process that makes frequent integration actually be the path of least resistance.

That's the lens for the rest of this chapter: not "which model is more modern," but "which model's incentives point the direction we actually want behavior to go."

---

## Part 2: GitFlow — The Long-Lived-Branch Model

### The actual model

GitFlow, popularized by Vincent Driessen in a widely-read 2010 blog post, organizes a repository around several long-lived and short-lived branch types working together:

- **`main`/`master`** — always reflects what's currently in production. Nothing lands here except finished, released code.
- **`develop`** — the integration branch. This is where features accumulate between releases; it's typically ahead of `main`.
- **`feature/*`** branches — cut from `develop`, one per feature, merged back into `develop` when the feature is done.
- **`release/*`** branches — cut from `develop` when it's time to prepare a release; this is where release-stabilization fixes happen, and it eventually merges into both `main` and back into `develop`.
- **`hotfix/*`** branches — cut directly from `main` for urgent production fixes, merged into both `main` and `develop` once resolved.

This is a genuinely coherent model, and it was popular for good reasons. It gives a clean answer to "what's in production right now" (`main`, always), a clean place for release-stabilization work to happen without freezing ongoing feature development (`release/*` branches, cut from `develop` while `develop` keeps moving), and a clear emergency path for production fixes that doesn't require untangling in-progress feature work (`hotfix/*`). For a team shipping on a quarterly or monthly release train, with a real, meaningful "release" as a discrete event, this maps naturally onto how the organization actually thinks about shipping software.

### Why it causes real problems at high deployment frequency

The trouble starts when a team's deployment frequency increases — which, per Session 1.1's DORA metrics discussion, is exactly the direction high-performing DevOps organizations are trying to move. GitFlow's structure assumes releases are periodic, deliberate events, and multiple long-lived branch types are exactly what generates the pain described in Part 1:

- **Feature branches live for the duration of a feature**, which, for anything nontrivial, is often days or weeks. During that whole window, the feature branch is silently diverging from `develop` as other feature branches merge in around it.
- **`develop` and `main` are themselves long-lived and can drift significantly** between releases, especially if release branches accumulate their own stabilization commits that need to be back-merged into `develop` — a step that's easy to forget and a common source of "wait, why did that bug come back" incidents.
- **The release branch adds an entire extra integration event.** Every release requires merging `develop` into `release/*`, stabilizing, then merging `release/*` into both `main` and `develop` — three merge events per release, on top of every feature branch's own merge into `develop`.
- **None of this maps onto continuous delivery.** If the goal is to deploy multiple times a day, an integration model built around infrequent, deliberate release *events* is structurally the wrong shape — you'd either have to violate GitFlow's own model (deploying straight from `develop` or from feature branches, defeating the point of having `main` mean "production") or accept that "release" happens rarely, capping deployment frequency by construction.

This is the direct tension with Flow from Session 1.1: GitFlow was designed for and works well in a world of periodic releases, but it actively resists the frequent, small, continuous integration that the Three Ways describes as the goal. It's not that GitFlow is "wrong" — it's that it optimizes for a release cadence that many organizations are actively trying to move away from.

---

## Part 3: Trunk-Based Development

### The actual model

Trunk-based development flips the default. There is one long-lived branch — the trunk (usually `main`) — and the entire discipline of the model is keeping that branch always releasable while still letting many people commit to it constantly. In practice this looks like:

- **Short-lived feature branches** (often living hours, rarely more than a day or two) or, on some teams, **commits made directly to trunk** by developers with strong test discipline.
- **Small, frequent merges** — a feature branch merges back as soon as its current small increment is done and passing CI, not when the entire feature is "finished."
- **Feature flags** to reconcile "merge small increments constantly" with "don't show users a half-built feature." Incomplete work merges into trunk behind a flag that's off by default, so the code is integrated (and tested against everyone else's latest changes) long before it's user-visible.

### Why it enables continuous delivery

Because trunk is always close to releasable, deploying it is a low-stakes, routine event rather than a special occasion requiring its own branch and stabilization ritual. The organizational effect mirrors Part 1's argument in reverse: small, frequent merges mean each individual merge is genuinely low-risk (little code, short divergence window, easy to review), which makes engineers *want* to merge again soon rather than let work pile up — a virtuous cycle instead of GitFlow's vicious one.

### What discipline it requires to work safely

Trunk-based development is not "skip the process and hope for the best" — it substitutes a different, arguably stricter set of disciplines for the branch-based safety net GitFlow provides:

- **A CI pipeline the team actually trusts**, run on every commit to trunk, fast enough that people wait for it rather than skip it. If trunk can silently break, "always releasable" is a fiction.
- **Feature flags treated as a real piece of infrastructure**, not an afterthought — with a convention for naming them, a way to see which flags exist and who owns them, and a process for retiring flags once a feature ships (a real operational cost trunk-based teams have to actively manage, or they accumulate stale flags indefinitely).
- **Small pull requests as a norm**, enforced culturally if not automatically — because the entire safety case for merging frequently to trunk depends on each merge being small enough to review carefully and reason about quickly.
- **Strong automated test coverage**, since trunk-based development trades "a human stabilizes a release branch for a week" for "the test suite has to catch what a human reviewer of a five-line diff would miss."

This is the trade-off in one sentence: GitFlow buys safety through isolation (long-lived branches keep unfinished work away from `main`) while trunk-based development buys safety through speed and small batches (nothing stays isolated long enough to diverge dangerously, and CI catches problems within minutes of introduction). Neither is "less rigorous" — they're different theories of where the risk actually lives.

---

## Part 4: A Worked Comparison

Consider the same feature under both models: a team needs to add a **new "export to CSV" button** to an existing reports dashboard. It's a real feature — new UI, a new backend endpoint, some data-formatting logic — that would reasonably take one developer about a week of total work.

### Under GitFlow

1. **Day 1** — Developer cuts `feature/csv-export` from `develop`.
2. **Days 1–5** — Works in isolation: builds the endpoint, the button, the formatting logic, committing only to the feature branch. Meanwhile, `develop` receives eleven other merged features from the rest of the team over the same week.
3. **Day 5** — Feature is "done." Developer merges `develop` into `feature/csv-export` first to catch up — and hits three merge conflicts, because two of those eleven other features touched the same dashboard-layout file and one touched the shared API-response serializer the CSV logic also uses. Resolving this takes half a day, partly because the developer has to reconstruct *why* the conflicting changes were made, since they weren't there when those decisions happened.
4. **Day 5.5** — `feature/csv-export` merges into `develop`. The feature is now integrated with the rest of the team's work for the first time all week.
5. **Two weeks later** — a release is scheduled. `release/2.14` is cut from `develop`. QA finds a bug in the CSV export interacting with a different feature that also landed during that window; a fix is committed directly to `release/2.14`.
6. **Release day** — `release/2.14` merges into `main` (ships) and back into `develop` (so the release-branch bugfix isn't lost). If someone forgets that second merge, the exact same CSV-export bug will resurface in the next release, because `develop` never got the fix.
7. **Total elapsed time from "feature complete" to "in production":** roughly two to three weeks, and the feature's actual integration with the rest of the team's work happened only twice — once at the Day 5.5 merge, once at release stabilization.

### Under trunk-based development

1. **Day 1** — Developer creates a short-lived branch (or commits straight to trunk, depending on team convention) and lands the new backend endpoint behind a `csv_export_enabled` feature flag, defaulted off. Small PR, reviewed and merged same day. CI passes; trunk is deployed to production that afternoon — the endpoint exists in production, but the flag keeps it invisible and inert.
2. **Day 2** — The export button UI lands, also flag-gated, same pattern: small PR, merged, deployed same day.
3. **Day 3** — The CSV-formatting logic lands, again small and flag-gated. Because each of these three merges was small and landed within a day of being written, there was essentially no window for someone else's change to conflict with it — and on the rare occasion a conflict did appear, it involved one day of divergence, not five.
4. **Day 4** — Developer flips the flag on for internal users only, verifies it in production with real traffic patterns, catches a minor formatting edge case with large datasets, fixes it in a same-day PR.
5. **Day 5** — Flag flipped on for all users. Feature is fully live.
6. **Total elapsed time from "feature complete" to "in production":** the feature was *already* in production, piece by piece, throughout the week — there's no separate "integration event" at the end, because integration happened continuously as a side effect of how the work was done.

The contrast isn't about which developer is more skilled — it's structural. GitFlow concentrates all of the integration risk into two big, infrequent events (the `develop` merge, the release-branch merge), each of which has to absorb weeks of accumulated divergence at once. Trunk-based development spreads that same risk across many small, frequent events, each of which is individually almost too small to be risky. The total amount of "integration work" that has to happen is similar either way — the question is whether you pay it in five small installments or two large ones.

---

## Part 5: Monorepo vs. Polyrepo

Repository topology is a related but separate decision: not "how does code merge," but "how many Git repositories does an organization's code live in at all."

### What each actually means

A **monorepo** holds many projects — sometimes an entire company's codebase — in a single repository. A **polyrepo** setup gives each project, service, or team its own separate repository. Neither is about codebase size in the sense of "how much code"; it's about how many independent version-control histories that code is split across.

### The real trade-offs

**Monorepo advantages:**
- **Atomic cross-project changes.** If a shared library's API changes and forty services depend on it, a monorepo lets one commit update the library and all forty call sites together, tested together, merged together. In a polyrepo world, that same change requires updating the library repo, publishing a new version, then opening (and coordinating, and waiting on) up to forty separate pull requests across forty separate repos, each potentially reviewed by a different team on a different schedule.
- **Shared tooling and consistent standards.** One CI configuration, one linter setup, one dependency-versioning policy can apply uniformly, rather than each repo drifting toward its own conventions over time.
- **Visibility.** Anyone can see the entire codebase's history and current state in one place, which matters for large-scale refactors and for understanding true cross-team dependencies.

**Monorepo costs:**
- **Build and CI scaling gets genuinely hard.** Running the full test suite on every commit stops being feasible once the repository is large enough — this is precisely why organizations that run large monorepos (Google is the most-cited real-world example, with a single repository spanning the large majority of its codebase) invest heavily in custom build systems with fine-grained dependency tracking, so only the parts of the graph actually affected by a change get rebuilt and retested.
- **Access control gets harder.** A single repository makes it structurally difficult to give one team narrow read/write access to only their part of the codebase without either exposing everything or building substantial custom tooling around path-based permissions.

**Polyrepo advantages:**
- **Clean ownership boundaries.** A repository per service maps cleanly onto a team owning that service, with its own access control, its own release cadence, its own CI pipeline tuned to its own needs — nothing to configure or negotiate with unrelated teams.
- **Independent versioning.** Each service can adopt a new dependency version, a new internal API, or a new release schedule on its own timeline, without coordinating a company-wide change. This is the natural fit for **microservice architectures**, where the entire point of the architecture is that services deploy and evolve independently of one another — most organizations running true microservices at scale use a polyrepo (or one-repo-per-service) pattern for exactly this reason.

**Polyrepo costs:**
- **Cross-repo changes become a coordination exercise.** The same shared-library-API-change scenario from above turns into: publish a new library version, then open, review, and merge a separate PR in every dependent repo, on that repo's own schedule — genuinely painful when a change needs to land everywhere at once (a security fix, say), because there's no way to make it atomic.
- **Duplicated tooling and drifting standards.** Without deliberate, ongoing investment in shared tooling (internal package registries, shared CI templates, common linting configs), polyrepo setups tend to drift toward each team reinventing its own conventions, which becomes its own maintenance tax.

### The judgment call: how do you actually decide?

There's no universally correct choice — but there is a real decision framework, not just "it depends" as a shrug. Weigh these three factors together:

1. **Team size and structure.** A small team (or a single team covering multiple services) has little to lose and a lot to gain from a monorepo — there's no real ownership boundary to protect, and atomic cross-project changes save real time. As an organization grows into many autonomous teams, the case for polyrepo (or per-team sub-repos even within a broader mono-structure) strengthens, because ownership boundaries start mattering more than convenience.
2. **Deployment frequency and independence needs.** If your services genuinely need to deploy on independent schedules — one team shipping ten times a day while another ships weekly, with no requirement to coordinate — polyrepo's independent versioning is a real asset, not just an administrative nicety. If most changes tend to span multiple services anyway, a monorepo's atomic commits remove an entire category of coordination overhead.
3. **Cross-team dependency patterns.** This is the crux. If teams are mostly independent, with narrow, stable, well-versioned interfaces between their services, polyrepo's isolation is a feature. If teams frequently need to make coordinated changes across service boundaries — a common pattern in earlier-stage organizations still discovering their service boundaries, or in platform/infrastructure teams whose changes fan out widely — a monorepo removes friction that would otherwise turn every cross-cutting change into a multi-week, multi-PR slog.

The pragmatic answer many organizations converge on at scale isn't a pure version of either: large companies running monorepos invest heavily in tooling that makes them behave, from an individual team's daily experience, almost like independent polyrepos (fine-grained CI scoping, path-based ownership and review requirements, independent deployability per package) — while large polyrepo organizations invest heavily in tooling to counter the coordination cost (internal package registries, shared CI templates, automated cross-repo dependency-bump tooling). The topology decision is real, but so is the fact that either choice, taken to scale, requires deliberate investment to keep its downsides from dominating.

---

## Points to Remember

- **A branching model is an organizational-design decision**, not a style preference — it determines integration frequency, batch size, and how long code sits isolated before merging, and those three factors compound into how painful merges become.
- **GitFlow** (develop/feature/release/hotfix branches) gives a clean model for periodic, deliberate releases, but its long-lived branches and multiple merge events work directly against high deployment frequency and continuous delivery.
- **Trunk-based development** (short-lived branches or direct-to-trunk commits, feature flags, frequent small merges) enables continuous delivery by spreading integration risk across many small events instead of concentrating it in a few large ones — but it requires trustworthy CI, disciplined feature-flag management, and small PRs as a cultural norm to work safely.
- **The same feature, traced through both models**, shows the difference isn't about developer skill — it's structural: GitFlow pays integration cost in large, infrequent installments; trunk-based development pays it in small, frequent ones.
- **Monorepo vs. polyrepo** trades atomic cross-project changes and shared tooling (monorepo) against clean ownership boundaries and independent versioning (polyrepo) — and the real decision hinges on team size, deployment-independence needs, and cross-team dependency patterns, not a universal "best practice."

---

## Quick Check: Fill in the Blanks

1. A branching model shapes integration frequency, __________, and how long code sits isolated before merging.
2. In GitFlow, urgent production fixes are made on a __________ branch cut directly from `main`.
3. Trunk-based development uses __________ to let incomplete work merge into trunk without being user-visible.
4. The direct tension between GitFlow and Session 1.1's "Flow" concept is that GitFlow's long-lived branches and periodic release events work against high __________ frequency.
5. A monorepo makes cross-project changes __________, while a polyrepo gives each team a clean __________ boundary but turns the same cross-project change into a multi-repo coordination effort.

**Answers:** 1. batch size — 2. hotfix — 3. feature flags — 4. deployment — 5. atomic, ownership

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-01/session-1.3-quiz.md`](../../assessments/quizzes/week-01/session-1.3-quiz.md) · Answer key: [`assessments/answer-keys/week-01/session-1.3-quiz-answers.md`](../../assessments/answer-keys/week-01/session-1.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how GitFlow and trunk-based development would each handle the same medium-sized feature — where does the risk and pain actually show up in each?"*
2. *"When would you recommend GitFlow over trunk-based development, if ever?"*
3. *"A company with 200 engineers across 15 teams is trying to decide between a monorepo and a polyrepo. What would you actually ask them before recommending one?"*
4. *"What does 'trunk always stays releasable' actually require operationally — what breaks if a team adopts trunk-based development without the supporting discipline?"*
5. *"How do large organizations that use a monorepo keep CI from becoming impossibly slow?"*

---

## Core path — guided activity

**Trunk-Based Workflow, Hands-On.** You'll set up a small local Git repository, implement a trivial feature-flag pattern (an environment-variable-gated code path), and walk through the actual sequence of small commits and merges that make up a safe trunk-based workflow — using real `git` commands you run yourself. Full instructions: [`codebase/exercises/week-01/session-1.3/`](../../codebase/exercises/week-01/session-1.3/).

## Pro path — extended challenge

You'll take on a more complex hypothetical org scenario — multiple teams, a target deployment frequency, and a specific cross-team dependency pattern — and produce a written branching-and-repo-topology recommendation, justified explicitly using this chapter's decision framework (team size, deployment-frequency needs, cross-team dependency patterns), rather than a one-line "use trunk-based development, it's more modern" answer.

## What's next

Session 1.4 — **The ML/AI Lifecycle vs. the Software Lifecycle** — looks at where MLOps diverges from the software delivery lifecycle this week has been building up: data as a first-class dependency, experiments instead of straightforward feature work, and non-determinism where traditional software expects reproducibility.
