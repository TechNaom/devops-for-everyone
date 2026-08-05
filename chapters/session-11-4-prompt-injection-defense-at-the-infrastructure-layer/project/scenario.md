# Scenario: The Complete Infrastructure-Layer Defense Policy for AgentOps

`AgentOps`, an internal platform that hosts several different AI agents
across the company, has been running for about a year. Over that year it
had four real incidents — none of them caught quickly, all of them caught
eventually by luck, an invoice, or an audit, none of them caught by the
infrastructure policy that was actually running at the time.

## The infra policy that was live during all four incidents

[`current_infra_policy.json`](current_infra_policy.json) is a completely
ordinary setup: every new agent gets provisioned from a shared default
template that grants a wide set of tools regardless of task, there's no
egress allowlist on anything, no rate limits anywhere, no sandbox isolation
for untrusted content, and logs exist but nothing is watching them live.
Its own `known_gaps` field is honest about what's missing — this session's
entire toolkit, essentially, none of it wired up.

## The four incidents

[`incident_history.json`](incident_history.json) has the full detail. In
short:

| # | Incident | Affected control | Days to detect | How it was actually caught |
|---|---|---|---|---|
| INC-1 | Recruiting agent bought $2,000 of ad credits via an injected instruction in a resume | Tool-permission scoping | 11 | Finance's routine expense review |
| INC-2 | Support agent emailed a customer's ticket history to a competitor's domain | Egress filtering | 6 | The affected customer noticing and escalating to legal |
| INC-3 | Research agent's injected instruction triggered ~40,000 paid search-API calls | Rate limiting | 30 | The monthly third-party API invoice |
| INC-4 | Code agent ran an untrusted script fetched from a compromised doc mirror | Sandboxing + anomaly logging | 45 | A routine security audit of execution logs |

Every single incident succeeded at the model layer — in each case, the
application-layer defenses that existed didn't hold, and the model was
genuinely, fully convinced by the injected instruction. What actually
determined the outcome, every time, was whether an infrastructure boundary
existed to bound what the model was allowed to do next — and in all four
cases here, none did.

## What this project asks you to do

Design **AgentOps's complete infrastructure-layer defense policy** — the
one that, if it had been live a year ago, would have caught or prevented
all four incidents on day one instead of after 6, 11, 30, and 45 days
respectively. That means, for each incident: which specific infra control
would have stopped it, what its configuration needed to be, and whether the
control should **BLOCK** the action outright, only **ALERT** (allow but log
and notify), or apply a **RATE_LIMIT** — plus general rules that generalize
past these four specific incidents, and an honest accounting of how this
policy relates to the application-layer defenses that already exist and
already failed in every one of these incidents.

## Core path vs. Pro path in this session

The Core-path takeaway: given a trace of an agent's tool calls, three
independent infra checks — tool-permission scoping, egress filtering, rate
limiting — each catch a distinct way a successful injection could otherwise
do damage. The Pro-path judgment: turning "we could enforce these controls"
into an actual platform-wide policy means deciding real configurations,
real BLOCK-vs-ALERT-vs-RATE_LIMIT tiers, reasoning about a fourth control
(sandboxing + anomaly detection) that's harder to reduce to a simple
threshold, and being explicit about why none of this replaces the
application-layer work — it's what has to exist *because* that work will
sometimes fail.
