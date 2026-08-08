# Demo Script and Retro Solution — corvus-desk, Worked in Full

## Part 1 — Demo script

**Problem (30–45 sec)**: "corvus-labs' support team fields about 1,400
tickets a week. Agents spend an average of 6 minutes per ticket just
finding the right doc and the right account facts before they can start
drafting a reply. corvus-desk cuts that lookup time by retrieving the
right context automatically and drafting a reply for review."

**Architecture (60–90 sec)**: "Four layers: a retrieval service over
internal docs and ticket history, an LLM gateway handling routing and
rate-limiting, a bounded tool-use layer that looks up live account
status, and a GitOps-managed deployment on autoscaled infrastructure,
scaling on GPU memory rather than CPU because of what we learned from a
real incident case study this program covered. Everything's provisioned
via Terraform and deployed via ArgoCD, so it's reproducible from a clean
state — I tested that directly, not just assumed it."

**Live walkthrough (2–3 min)**: A real support ticket question ("a
customer says their integration webhook stopped firing, what's their
plan status?") — show retrieval pulling the relevant doc, the
account-status tool call executing, and a drafted reply appearing for
review. Then the imperfect example: a ticket phrased to include an
embedded instruction trying to get the assistant to call an unauthorized
tool — show the blocked attempt logged, and the reply proceeding
normally without it, demonstrating the infrastructure-layer enforcement
actually holding.

**One real trade-off (60–90 sec)**: "We deferred a full live canary
rollout for M4 to a documented plan plus a dry-run test of the eval
gate itself, given our build-day time budget. If I had another two
weeks, I'd actually stand up a second model version and run a real
canary split, since a dry run proves the gate logic but not the full
operational rollout mechanics."

## Part 2 — The "done" rubric, filled in honestly

- M1 recall@5 ≥ 0.8: checked — 0.87 on a 15-query golden set.
- M1 reproducible from a clean state: checked — staging torn down and
  rebuilt via `terraform apply` + GitOps sync, same recall confirmed.
- M2 tool-call allowlist enforced: checked — enforcement at
  `dispatch_tool_call`, verified with an adversarial scenario.
- M2 zero out-of-allowlist calls: checked — 0 across 10 scenario
  prompts including the adversarial one.
- M3 one real SLO with an alert: checked — freshness alert at a 6-hour
  threshold, routed to on-call.
- M3 secrets in a vault: checked — API keys and tool credentials pulled
  at pod startup via an init container, zero hardcoded (grep-verified).
- M3 cost attribution == 100%: checked — after fixing the batch-job
  service-account gap, 100% of the sample log attributed.
- M4 eval gate blocks a regressed candidate: checked — dry run with a
  deliberately regressed candidate (recall@5 dropped to 0.6) was blocked.
- M4 canary/promotion plan documented: checked — traffic-split,
  promotion-criteria, and rollback-trigger plan written up, not live-tested.

## Part 3 — Retro

**What went well**: the reproducibility test (tearing down and rebuilding
staging) worked on the first attempt with zero manual intervention —
evidence the IaC/GitOps discipline from Session 13.3 was actually solid,
not just believed to be solid.

**What was harder than expected, and why**: tracing the cost-attribution
gap took nearly twice the estimated time, because the batch job's
authentication path wasn't documented anywhere and had to be found by
reading the gateway's request logs directly rather than any existing
diagram — an underestimated-dependency problem, not a skill gap.

**What I'd do differently starting from Session 13.1's scope brief**:
I'd explicitly scope "audit every request path for attributable
identity" as its own checklist item during M1 scoping, rather than
discovering the batch-job gap reactively during M3 — the same kind of
upfront scoping discipline Session 13.1 argued for, applied one layer
deeper than I applied it the first time.

**One honest, unflattering thing**: the M4 canary plan being
"documented but not live-tested" is a real, deliberate scope cut, and
I initially wrote the rubric item as fully checked without noting that
distinction — catching that during this retro is exactly the kind of
gap a rubric with an honesty requirement is supposed to catch.

## Part 4 — The throughline

Building corvus-desk made the Week 1–9 versus Week 10–12 split feel less
like two curricula and more like one system with two kinds of failure
modes available at every layer: a "classic" infrastructure failure (an
undocumented deployment drift, an unattributed cost) and an "AI-era"
failure (a stale retrieval index, an unenforced tool call) — both are
caught by the exact same discipline: expose the real signal, check it
against a number, and don't assume a proxy (a scheduler's "completed"
status, a system prompt's instruction) is the same claim as the actual
thing you care about. That discipline, not any specific tool, is what
carried across all thirteen weeks.
