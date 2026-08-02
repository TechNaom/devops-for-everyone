# Session 9.6: Week 9 Lab — Mini Build Day

**Week:** 9 — Cloud & AI Platform Engineering
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, Week 9 built the whole discipline of treating "the platform" as a real system
with real boundaries, not a vague aspiration: a vendor-agnostic mental model of compute, network,
storage, and IAM that holds regardless of which cloud you're standing in (Session 9.1); how real
organizations structure multi-account landing zones so that boundary is actually enforced, not just
described in a wiki page (Session 9.2); what an internal developer platform actually is, and the
sharp distinction between a paved road that genuinely reduces what an engineer needs to understand
and an abstraction that just renames the same complexity (Session 9.3); the concrete building
blocks an AI platform team assembles — model registries, feature stores, vector-DB infrastructure —
and why a model existing in a registry is not the same claim as a model being safe to serve
(Session 9.4); and how an LLM gateway routes, caches, and rate-limits calls organization-wide, with
quota enforcement as a deliberate policy decision rather than a silent failure (Session 9.5). Today,
none of that is new information. Today is about proving to yourself that it connects, by designing
and partially implementing a minimal internal AI platform — a model registry, a gateway that routes
requests to it, and one served model — tied together end to end.

This is the same instinct Session 8.6 built at the end of Week 8, aimed at a different layer of the
stack. There, the discipline was "a canary rollout that looks like it's working can still be
quietly regressing in exactly the way infrastructure health checks can't see, and can still be
judged on a sample too small to mean anything either way." Here, that same discipline holds one
layer up: a gateway that routes a request successfully isn't automatically routing it *correctly* —
it has to check that the model it's about to serve is actually promoted, not merely registered, and
it has to treat quota exhaustion (and quota *absence*) as a real policy decision with a real
response, not a silent failure in either direction. The whole week's worth of judgment calls —
vendor-agnostic infrastructure boundaries, landing-zone account structure, paved-road platform
design, registry promotion status, and gateway quota enforcement — has to show up in one small,
connected tool, not five separate facts recited on a quiz.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Today's build is one small, complete simulation of a minimal internal AI platform: a model
registry, a gateway that routes incoming requests to whichever registered model is actually
production-ready, and the team-level quota boundary that platform enforces.

**The shape, end to end:**

- **`model_registry.json` — registered model VERSIONS, exactly the shape Session 9.4 argued a
  registry needs.** Each entry has a `name`, `version`, `eval_score`, `lineage` (the version it was
  trained or fine-tuned from), and `promotion_status` (`"promoted"`, `"staged"`, or `"retired"`).
  Only a `promoted` version is production-ready to serve real traffic — a model existing in the
  registry, even with a strong `eval_score`, is not the same claim as it being safe to serve.
- **`gateway_requests.json` — simulated incoming requests, standing in for Session 9.5's gateway
  layer.** No real LLM API, no real HTTP traffic — just a JSON file listing each request's
  `team`, the `model` it wants served, and an `estimated_tokens` cost.
- **`team_quotas.json` — each team's token ceiling and consumption so far**, the account/team
  boundary this minimal platform lives inside (Sessions 9.1 and 9.2's landing-zone and IAM
  boundary argument, made concrete as a quota instead of an IAM policy).
- **One router, `model_gateway_router.py`, that reconciles all three.** For each request, it looks
  up the currently `promoted` version of the requested model, checks the requesting team's quota,
  and decides exactly one of two outcomes: `ROUTED` (logging which model version actually served
  it, and updating the team's running quota) or `REJECTED` (no promoted model registered for that
  name at all, or the team's quota can't cover this request's cost).
- **The decision writes an updated quota ledger and a routing log, not just a printed verdict.**
  This is the detail that turns the tool from a report generator into an actual platform component:
  a real gateway's quota enforcement only means anything if the next request sees the *updated*
  total, and a real audit trail needs a durable record of which model version actually served each
  request — not a transcript that only exists in whoever happened to be watching the terminal.

<div class="diagram">
System shape

model_registry.json (9.4)         gateway_requests.json (9.5)      team_quotas.json (9.1, 9.2)
  models: [
    {name, version,                 [{request_id, team,              {team: {token_quota,
     eval_score, lineage,             model, estimated_tokens},               tokens_used}}
     promotion_status}, ...]          ...]
              \                                |                              /
               \                               |                             /
                v                              v                            v
                        model_gateway_router.py
                        1. find_promoted_model      -- registered? PROMOTED specifically?
                        2. check_team_quota         -- known team? enough headroom?
                        3. route_request             -- ROUTED (log version + update quota)
                                                          or REJECTED (registry gap / quota)
                                  |
                                  v
                  routing_log.json + team_quotas.next.json
                  (the durable record a real gateway would actually produce)
</div>

Notice what this deliberately is, and isn't. It isn't a real internal AI platform — there's no real
cloud account or IAM boundary actually being enforced, no real LLM being called, no real gateway
proxy actually routing HTTP traffic, and `gateway_requests.json`'s requests are simulated, not real
inbound calls. It *is* a real, structurally complete simulation of the full registry-gateway-quota
chain this week's other five sessions covered by name: a vendor-agnostic account/IAM boundary the
platform lives inside (9.1, 9.2), a paved-road self-service surface a team interacts with instead
of hand-rolling their own routing logic (9.3), a registry that distinguishes "registered" from
"production-ready" (9.4), and a gateway that enforces routing and quota as real, structural
decisions rather than conventions someone might forget (9.5). Whether that router actually embodies
the week's judgment calls — or just technically runs — is exactly what Part 3 walks through.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Three input files: <code>model_registry.json</code> (registered versions with promotion status), <code>gateway_requests.json</code> (simulated incoming requests), and <code>team_quotas.json</code> (per-team token ceilings).</li>
<li>One router decides ROUTED or REJECTED per request, and writes both a routing log and an updated quota ledger.</li>
<li>No real cloud, cluster, or LLM API anywhere — this is a stdlib-only simulation, consistent with every other exercise in this course.</li>
</ul>
</div>

---

## Part 2: The Build, Step by Step

**Step 1 — Design the three input files' shapes before writing any routing logic.**
`model_registry.json` needs `promotion_status` as a first-class field, not an afterthought — the
whole point of Session 9.4's registry argument is that "registered" and "production-ready" are
different claims, and the data model has to be able to represent both a model's best-scoring
version *and* its actually-promoted version disagreeing with each other.

**Step 2 — Check the registry before checking quota, and mean it.** This is Session 9.4's core
judgment call, applied structurally: a request against a model with no `promoted` version has
nothing to route to, full stop, regardless of how much quota headroom the requesting team has.
Checking quota first would waste a lookup on a request that was never routable, and worse, would
report a misleading rejection reason ("quota exceeded") on a request whose real problem was a
registry gap.

```python
def route_request(request, registry, team_quotas):
    promoted = find_promoted_model(registry, request["model"])
    if promoted is None:
        return {"status": "REJECTED", "reason": "no promoted version registered..."}

    # only now does quota get checked
    ...
```

**Step 3 — Fail closed on unknown teams, not open.** `check_team_quota` has to treat a team with no
entry in `team_quotas.json` as *not allowed*, not as unlimited. This is Session 9.5's quota
argument made literal: quota exhaustion (and quota absence) has to be a deliberate policy decision
with a clear response, never a silent pass-through.

**Step 4 — Route with a side effect, not just a verdict.** A successful route has to actually
increment `team_quotas[team_name]["tokens_used"]` — in place, immediately — so that the *next*
request in the same batch sees the updated total. A router that computes the right decision for
every request in isolation, but never updates the running total, will look correct on the first
request to any given team and silently under-enforce quota on every request after it.

```python
if allowed:
    team_quotas[team_name]["tokens_used"] += estimated_tokens
    # ...return a ROUTED decision
```

**Step 5 — Write the decisions and the updated quota state back out, not just print them.**
`routing_log.json` (one entry per request, ROUTED or REJECTED, with a reason) and
`team_quotas.next.json` (the ledger after the whole batch) are the router's real output — the same
principle Session 8.6's `desired_state.next.json` established one week ago, now applied to a
gateway's decisions instead of a rollout controller's.

<details class="go-deeper">
<summary>Go Deeper: why "registered" and "promoted" have to be different fields, not one status</summary>
<p>
It would be simpler to give each model exactly one registry entry with no separate promotion
concept — "the model is in the registry, therefore it's servable." That collapses two genuinely
different facts into one: a model version being evaluated, tracked, and given a lineage (registered)
is a claim about bookkeeping, while a model version being cleared to serve real production traffic
(promoted) is a claim about a real gate having been passed — an eval score threshold, a canary
rollout (Week 8's whole subject), a human sign-off, or some combination. Keeping them as separate
concepts is what lets a registry hold a newer, better-scoring version (`v4`, staged, being
evaluated) alongside the version actually serving traffic (`v3`, promoted) at the same time, without
either one silently overwriting the other's role. This is the same "declared vs. observed, kept
deliberately separate" instinct Session 8.3 built for GitOps, applied one layer up: "tracked" and
"safe to serve" are different claims, and conflating them into one field would make it structurally
impossible to represent a model that's registered but not yet trusted.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Five steps: design the three file shapes &rarr; check the registry before quota &rarr; fail closed on unknown teams &rarr; route with a side effect (update the quota) &rarr; write the decisions and updated quota state back out.</li>
<li>A model existing in the registry and a model being <code>promoted</code> are different claims — routing has to check the second, not just the first.</li>
<li>The router's real output is a routing log and an updated quota ledger, not a printed verdict.</li>
</ul>
</div>

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a router that reads all three files, prints a plausible-looking
decision, and technically "runs" — while still missing the actual judgment calls this week spent
five sessions building.

<div class="what-is">
<span class="label">Done technically (passes, but misses the point)</span>
A version of <code>find_promoted_model</code> that just returns the first registry entry matching a
model's name — ignoring <code>promotion_status</code> entirely — will "work" on most test files,
because most hand-built registry data happens to list a model's main version first. But hand it
this session's actual <code>model_registry.json</code>, where <code>support-bot</code>'s
<code>"retired"</code> <code>v2</code> is listed before its <code>"promoted"</code> <code>v3</code>,
and it can silently route production traffic to a retired version with no error, no warning, just
the wrong model quietly serving real requests. Separately, a version of <code>route_request</code>
that computes the correct ROUTED/REJECTED decision for each request but never actually updates
<code>team_quotas[team_name]["tokens_used"]</code> "looks" done — every individual decision it
prints is correct in isolation — while silently failing to enforce anything across a batch: a team
that should have been rejected on its third request of the day sails through, because the running
total the code was supposed to be tracking never actually moved.
</div>

<div class="what-is">
<span class="label">Done well (the actual goal)</span>
The registry is checked on <code>promotion_status</code> specifically, every time, regardless of
what order entries happen to appear in the file — because "registered" and "production-ready" are
different claims, and only one of them is safe to route traffic against. Quota is checked second,
and only after a promoted model is confirmed to exist, so a rejection reason always names the real,
most fundamental problem rather than whichever check happened to run first. And every successful
route actually updates the shared quota state, in place, immediately — so a batch of requests
against the same team behaves like a real running ledger, not five independent snapshots that never
talk to each other. The registry, the gateway, and the quota boundary are treated as one connected
system with a real order of operations, the way Sessions 9.1 through 9.5 argued a real platform has
to be — not as three unrelated checks that happen to run in the same script.
</div>

<p>
The distinction that matters isn't more fields, or more thresholds — it's whether "registered" and
"promoted" are actually treated as different claims requiring different evidence, and whether a
decision that depends on shared state (a team's running quota) actually updates that state instead
of computing each request's answer in a vacuum. That's the same lesson Session 8.6 taught for a
canary rollout's promote/rollback decision, now one layer up the stack: a build that runs without
error and a build that actually embodies the week's judgment calls are not the same claim, and only
one of them is actually done.
</p>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Ignoring <code>promotion_status</code> (or trusting array order instead of it) produces a router that silently serves the wrong model the moment real data isn't conveniently ordered.</li>
<li>A "done technically" router computes the right decision per request in isolation; a "done well" one actually updates the shared quota state those decisions depend on.</li>
<li>Registry, gateway, and quota are one connected system with a real order of operations, not three independent checks.</li>
</ul>
</div>

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before Week 9's written exam, take five honest minutes to answer these for yourself:

- Could you explain, without looking back at any chapter, why a model existing in the registry and
  a model being safe to serve are two different claims — not "it depends," but the actual reason a
  high `eval_score` on a `staged` version doesn't make it routable? If that's fuzzy, Session 9.4 is
  worth a second pass.
- When you filled in `route_request`, did it occur to you immediately that a successful route needs
  to update `team_quotas` in place, or did you first write a version that computed the right
  decision per request but never touched the shared quota state?
- If someone handed you this exact router and its three input files right now and asked "would you
  trust this to run unattended in front of real traffic," could you give a real answer — naming
  which failure mode (a registry gap, a quota rejection, an unknown team) you'd want a loud alert
  for versus which is fine to just log and move on?

This isn't busywork. Week 10 builds directly on top of the assumption that a minimal platform like
this one is already running — because Observability & SRE for AI Systems raises the next layer of
this same question: once requests are actually being routed and quota is actually being enforced,
how do you know, in real time, whether the thing you built is actually healthy, not just whether it
technically ran without crashing.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Shaky on registered-vs-promoted &rarr; Session 9.4. Shaky on quota-as-a-policy-decision &rarr; Session 9.5. Shaky on the account/team boundary underneath all of it &rarr; Sessions 9.1 and 9.2.</li>
<li>Being able to say which of a registry gap, a quota rejection, or an unknown team deserves a loud alert versus a quiet log line is the specific skill this build builds.</li>
<li>Honest self-assessment now is cheaper than discovering a gap later.</li>
</ul>
</div>

---

## Points to Remember

- **A model existing in the registry is not the same claim as it being safe to serve.**
  `find_promoted_model` filters on `promotion_status == "promoted"` specifically — a higher
  `eval_score` on a `staged` version never overrides that gate.
- **The registry is checked before quota, and short-circuits everything below it.** A request
  against a model with no promoted version is rejected outright, regardless of the requesting
  team's quota standing — there's nothing to route to, so quota is irrelevant.
- **Quota enforcement fails closed for unknown teams.** A team with no entry in `team_quotas.json`
  is treated as *not allowed*, not as unlimited — an unconfigured quota is a policy gap, not a free
  pass.
- **A successful route has a real side effect: the shared quota state actually updates.**
  `team_quotas[team_name]["tokens_used"]` is incremented in place, immediately, so later requests
  in the same batch see the updated total — a router that computes correct decisions in isolation
  but never updates shared state isn't actually enforcing anything past the first request.
- **This build reuses every earlier session's rules as one connected system, not five separate
  facts.** A vendor-agnostic compute/network/storage/IAM model explains what this platform's
  boundary is actually made of (9.1); landing-zone account structure explains where that boundary
  actually lives (9.2); the paved-road argument explains why a router like this exists instead of
  every team hand-rolling its own (9.3); the registry's promotion status explains the router's first
  check (9.4); and the gateway's quota enforcement explains its second (9.5).

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-09/session-9.6-quiz.md`](../../assessments/quizzes/week-09/session-9.6-quiz.md) · Answer key: [`assessments/answer-keys/week-09/session-9.6-quiz-answers.md`](../../assessments/answer-keys/week-09/session-9.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd design a minimal internal AI platform for one served model — what
   does the registry actually need to track, what does the gateway need to check before routing a
   request, and what does the account/team boundary underneath all of it need to enforce?"*
2. *"A model has two registered versions — an older one that's promoted, and a newer one with a
   better eval score that's still staged. A teammate wants the gateway to route to whichever
   version scores higher. What's your actual objection, if you have one?"*
3. *"Your gateway router decides `ROUTED` or `REJECTED` correctly for every request when you test
   them one at a time, but processing a batch of five requests from the same team lets them
   collectively blow through their quota. What's actually wrong with the implementation?"*
4. *"Design the two possible outcomes of routing a gateway request against a registry and a quota
   boundary — what are they, and what's the actual difference between rejecting for a registry gap
   versus rejecting for a quota problem?"*
5. *"If you had to pick exactly one failure mode — a registry gap, a quota rejection, or a request
   from an unconfigured team — to page a human immediately versus just logging it, which would you
   pick, and why not the others?"*

The full Week 9 written exam, covering all six sessions, is in [`assessments/written-exams/week-09-exam.md`](../../assessments/written-exams/week-09-exam.md).

---

## Core path — guided activity

Build the full `model_gateway_router.py` described in Part 1 — implement `find_promoted_model`,
`check_team_quota`, and `route_request` — then run it against the provided
`model_registry.json` + `gateway_requests.json` + `team_quotas.json`, and confirm your printed
report, `routing_log.json`, and `team_quotas.next.json` match the reference solution exactly: two
requests `ROUTED` (both served by `support-bot v3`) and three `REJECTED` (one quota-exceeded, one
registry gap against `doc-summarizer`, one unconfigured team). Full starter structure:
[`codebase/exercises/week-09/session-9.6/`](../../codebase/exercises/week-09/session-9.6/).

## Pro path — extended challenge

Extend `model_gateway_router.py` with one additional, genuinely useful check of your own design —
for instance, a per-request `max_tokens_per_request` ceiling independent of a team's overall quota,
or a fallback that routes to a different promoted model entirely if the requested one's registry
entry is malformed. Then write a short paragraph, from a platform-team lead's seat, on which of this
router's rejection reasons you'd want to trigger an immediate alert versus which are fine to just
log and move on — the same required-vs-advisory line Sessions 1.6 through 8.6 have each raised, now
applied to a live gateway's routing decisions.

## What's next

**Week 9's written exam** covers all six sessions — cloud architecture fundamentals, landing zones
and account structure, platform engineering, the building blocks of an AI platform, the LLM
gateway/routing layer, and this session's synthesis build. Week 10 picks up with Observability &
SRE for AI Systems, building directly on the assumption that a minimal platform like the one built
today is already running — and asking what it actually takes to know, in real time, whether it's
healthy.
