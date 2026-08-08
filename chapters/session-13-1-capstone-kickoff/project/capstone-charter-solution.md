# Capstone Charter Solution — corvus-desk, Worked in Full

This is `corvus-desk`'s own charter, filled out completely, as the
reference answer for `capstone-charter-worksheet.md`. If you scoped your
own capstone instead, use this as a model for the *shape* of a complete
answer, not as an answer key to copy from.

## Part 1 — The four questions

1. **Who is this for**: corvus-labs support agents — specifically, the
   ~14-person support team fielding roughly 1,400 tickets/week, a
   meaningful share of which are repeat questions answerable from
   existing docs and the customer's own account history. The pain point
   is concrete: ~6 minutes per ticket spent finding context before an
   agent can even start drafting a reply.
2. **What it does**: retrieves relevant internal docs and prior ticket
   history for an incoming question (RAG), calls a live account-status
   tool for account-specific facts, and drafts a reply for a human agent
   to review and send. Nothing more.
3. **What "done" looks like**: the four milestones in Part 3 below, each
   with a numeric acceptance bar, all passing against fixed test data.
4. **Explicitly out of scope, and why**:
   - *Auto-sending replies* — bounds the blast radius of a bad retrieval
     or a hallucinated account fact; a human catches it before a customer
     sees it. This is a deliberate scope decision, not a technology gap.
   - *Multi-language support* — corvus-labs' support queue is
     English-only today; building translation infrastructure for a
     problem that doesn't exist yet would eat build time the actual pain
     point needs.
   - *From-scratch fine-tuning* — an existing hosted or open-weight model
     plus RAG is sufficient for this problem, and a fine-tuning pipeline
     is itself a multi-week project (Session 12.3 territory), not a
     four-session capstone add-on.
   - *A public-facing customer chat surface* — this is an internal
     productivity tool for agents, not a product; a customer-facing
     surface changes the security and compliance bar entirely and isn't
     what corvus-labs asked for.

## Part 2 — Architecture, mapped to Weeks 1–12

| Layer (Week) | What corvus-desk does here |
|---|---|
| Containers (Week 4) | The retrieval + generation service ships as a multi-stage-built container image with a pinned base image and a non-root user. |
| Kubernetes (Weeks 5–6) | Deployed as a Deployment + Service behind an HPA scaling on request queue depth, in a namespace with resource requests/limits set. |
| Infrastructure as Code (Week 7) | The cluster, node pool, and networking are provisioned via a Terraform module, tagged for cost attribution per Week 7.5. |
| GitOps (Week 8) | Deploys are managed by an ArgoCD Application watching a manifests repo — no `kubectl apply` by hand. |
| Cloud / platform engineering (Week 9) | Sits behind an internal LLM gateway handling routing and rate-limiting to the underlying model provider. |
| Observability (Week 10) | Latency and retrieval-freshness metrics exported, one SLO (p95 latency) with a real alert. |
| Security & FinOps (Week 11) | Secrets (API keys, tool credentials) pulled from a vault, an infrastructure-layer prompt-injection boundary on the tool-call layer, and a token-cost report attributed by simulated requesting team. |
| MLOps/LLMOps (Week 12) | A retrieval-quality eval gate blocks a regressing change from promoting; a canary plan exists for a new model/prompt version. |

## Part 3 — Milestones and numeric acceptance bars

1. **M1**: retrieval recall@5 ≥ 0.8 on a fixed 15-query golden set; a
   fresh `terraform apply` + GitOps sync reproduces the environment from
   a clean state with zero manual steps.
2. **M2**: 10 fixed scenario prompts each produce a reply that correctly
   incorporates the account-status tool's result; 0 out-of-allowlist
   tool-call attempts across the same 10-prompt set.
3. **M3**: 1 SLO (p95 latency) with a real alerting rule wired to it; a
   sample token-usage log of at least 50 requests is 100% attributed to
   a requesting team, with no "unknown" bucket.
4. **M4**: a deliberately regressed retrieval candidate (recall@5 dropped
   below 0.6) is caught and blocked by the eval gate in a dry run; a
   5–7 minute demo script covers problem, architecture, a live
   walkthrough, and one named trade-off worth revisiting.

## Part 4 — Pressure-testing the scope

1. **The next thing to cut, if forced**: the canary rollout plan in M4
   could be scoped down from "implemented and tested" to "designed and
   documented, dry-run only" — it demonstrates the same judgment without
   requiring a second live model version to actually roll out against.
2. **corvus-desk's own wave-9 version**: attempting five different
   retrieval strategies (dense, sparse, hybrid, reranked, and
   agentic-multi-hop) benchmarked against each other, plus a
   from-scratch fine-tune of the base model, plus a public demo site with
   authentication and multi-tenant workspaces — all before a single
   strategy is deployed behind GitOps with a real SLO. That's the exact
   shape of the wave-9 failure, just wearing corvus-desk's feature list
   instead of a generic one.
3. **Running the charter through the Core exercise's checks by hand**:
   every field above has real content (no missing/blank fields); the
   out-of-scope list has four named items (non-empty); every acceptance
   bar in Part 3 contains an explicit number (`0.8`, `15`, `10`, `0`,
   `1`, `100%`, `50`, `0.6`, `5–7`) — this charter would pass
   `scope_validator.py`'s three checks cleanly, which is exactly the
   point: a good charter is one that survives being checked mechanically,
   not just one that reads well.
