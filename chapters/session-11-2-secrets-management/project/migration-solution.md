# Migration Solution: Vault Migration & Rotation Policy for infer-svc

This is a reference — full reasoning, not just a table. Real teams could
land on slightly different specific cadences; what should match is the
*shape* of the reasoning: per-service scoping as the single highest-value
fix, a rotation cadence sized to each secret type's actual risk rather
than one blanket number, and a deliberate, justified list of what's left
for later.

## Part 1 — Vault migration priority order

| Secret / service | Priority | Why |
|---|---|---|
| Shared `LLM_API_KEY` used by all five services | **P0 — this week** | This is the exact secret that caused the incident, and it's the one piece of sprawl that turns any single service's mistake into all five services' incident. Splitting it into five scoped keys is both the highest-value fix and one of the smaller migration efforts, since it's a single credential type used the same way everywhere. |
| `infer-svc`'s database credential | **P1 — this quarter** | Real risk (data access), but it's already service-scoped by nature — a database credential isn't typically shared across unrelated services the way the LLM key was. The urgency here is migrating it into the vault for dynamic short-lived credentials and an audit trail, not fixing a scoping failure it doesn't have. |
| `nightly-summarizer`'s and `dataset-labeler`'s batch-job credentials | **P2 — eventually** | Lower urgency: no user-facing exposure if briefly broken by a migration mistake, and their blast radius (per Part 2) is smaller than a customer-facing service's. Worth migrating for consistency and audit-trail value, but not worth pulling engineering time away from the P0/P1 items to do first. |
| `support-bot-service`'s customer-data database credential | **P0 — this week, alongside the LLM key** | Customer data access, customer-facing service — the combination of real sensitivity and real user exposure puts this at the same urgency tier as the LLM key fix, even though it wasn't the credential involved in this specific incident. A postmortem's job is partly to ask "what else looks like this," not just fix the exact thing that broke. |

1. **The single most direct fix: giving each service its own scoped LLM
   API key**, instead of continuing to share one. Almost the entire 40
   minutes was spent on work that only existed because the key was shared:
   14 minutes figuring out which services even used it, 5 minutes failing
   to get a clean spend baseline because usage was blended, and a chunk of
   the final 10 minutes coordinating a careful, sequenced redeploy across
   all five services instead of one. With per-service keys, revoking
   `infer-svc`'s specific key the moment its repo was flagged would have
   had zero effect on the other four services — no investigation phase,
   no blended billing confusion, no multi-service redeploy sequence. This
   single change, on its own, turns the incident into "revoke one key,
   redeploy one service" — closer to the lesson's "under 2 minutes" story
   than its "40 minutes" one.
2. **A rotation cadence would have reduced the exposure window, but not
   eliminated the incident's core problem.** If the key had been rotated
   even every 30 days, there's a real chance it would have already been
   invalid by the time the six-week-old fork was discovered — turning a
   live, exploitable exposure into a dead, low-consequence one. That's a
   genuine reduction in severity. But rotation alone doesn't fix the
   scoping problem: even a freshly-rotated shared key, if it leaked the
   day after rotation, would still require the same 14-minute "who even
   uses this" investigation and the same coordinated five-service
   redeploy. Rotation shrinks the exposure window; scoping is what removes
   the multi-service blast radius. Both matter, but they fix different
   parts of the timeline.

## Part 2 — Scoping and rotation policy going forward

| Secret type | Scoping | Rotation cadence | Emergency trigger |
|---|---|---|---|
| LLM API keys (per-service) | One key per service, never shared across services, issued and tracked in the vault with each service's name attached | 30-day scheduled rotation, fetched live by each service rather than baked in at deploy time | Immediate revocation on any secret-scanning alert, any unexplained spend spike attributable to that specific key, or any service compromise report |
| Database credentials | Dynamic, short-lived credentials issued per connection/session via the vault (e.g., 1-hour TTL), rather than one static password | No manual rotation needed — dynamic issuance makes "rotation" continuous by construction | Immediate revocation of the vault role if a credential is found in a log, image, or unexpected location |
| Batch-job service credentials (`nightly-summarizer`, `dataset-labeler`) | Scoped per job, vault-issued, dynamic if the underlying resource supports it | 90-day scheduled rotation — longer cycle than customer-facing services, justified below | Immediate revocation if the job's credential appears outside its own deploy config |
| CI/CD publishing tokens | Scoped to the specific package/pipeline that needs to publish, never a shared org-wide token | 60-day scheduled rotation, plus mandatory rotation immediately after any public/private repo visibility change | Immediate revocation on any CI log echo, fork creation on a repo that references it, or unexpected publish event |

1. **Each service gets its own key because the incident's cost scaled
   directly with how many services one shared key touched.** With
   `infer-svc`, `recommendation-service`, and `support-bot-service` each
   holding a separately-issued key, a leak from any one of their repos
   would only require revoking and replacing that one service's key — no
   investigation into "who else uses this," no blended billing confusion,
   no multi-service coordinated redeploy. Applied to this actual incident:
   only `infer-svc` would have needed to respond at all, and the other two
   customer-facing services (plus both batch jobs) would have had zero
   involvement, zero downtime, and zero investigation time.
2. **"No user-facing impact if briefly unavailable" changes the rotation
   cadence, but doesn't mean "don't bother."** A batch job's credential is
   lower-urgency to migrate first (Part 1) and can tolerate a longer
   rotation cycle (90 days vs. 30) because a rotation mistake that
   temporarily breaks it doesn't page anyone or affect a customer — the
   cost of a *routine* rotation going wrong is lower. But the cost of a
   *leaked* batch-job credential isn't necessarily lower: `dataset-labeler`
   likely has access to training data, which per Sub-topic 4 of the lesson
   is itself a sensitive asset. The rotation cadence reflects operational
   risk tolerance (how bad is it if rotation itself causes a hiccup); it
   doesn't mean the credential's leak-risk is being ignored — that's
   exactly why it's still fully migrated to the vault, scoped, and
   revocable on the same emergency trigger as anything else.

## Part 3 — What NOT to rush

| Deliberately not prioritized | Why not |
|---|---|
| A sub-hour rotation cycle for every secret regardless of type | See below — real overhead, no proportional safety gain for most secret types given dynamic credentials already bound most of the exposure window that matters. |
| Migrating the two batch jobs' credentials in the same week as the P0 items | Lower urgency per Part 1 — no user-facing exposure, and pulling engineering time from the P0 fixes (shared LLM key, support-bot's customer-data credential) to do lower-risk work first would be prioritizing comfort over actual incident-reduction value. |
| Building a fully custom internal secrets-scanning tool instead of adopting an existing one (e.g., Gitleaks) as a pre-commit and CI-stage check | The incident's root cause wasn't "we lacked a scanning tool" — GitHub's own scanning caught the leak. The gap was response speed and blast radius, not detection. Engineering time is better spent on the vault migration and scoping fix than building custom detection tooling duplicating what an existing, proven tool already does adequately. |

1. **A fixed 15-minute rotation cycle for everything is the same mistake
   in the other direction.** Once credentials are dynamic and short-lived
   (the database-credential row in Part 2), "rotation" in the traditional
   sense is already happening continuously — there's no meaningful safety
   gain from also forcing a manual 15-minute cycle on top of that. For
   secret types that aren't naturally dynamic (a CI publishing token, for
   instance), a 15-minute cycle means the automation rotating it runs
   constantly, and any bug in that automation now has the blast radius of
   breaking the pipeline every 15 minutes instead of every 60 days —
   trading a rare, well-tested rotation event for a frequent one that's
   far more likely to eventually misfire during business hours. Shorter
   isn't free; it's a direct trade of engineering reliability risk against
   a marginal reduction in an already-small exposure window.
2. **Sequence them, don't migrate all five simultaneously — and the order
   is `infer-svc` and `support-bot-service` first, then
   `recommendation-service`, then the two batch jobs last.**
   `infer-svc` leaked the actual credential in this incident and is the
   highest-traffic consumer; `support-bot-service` is customer-facing with
   the highest severity if a migration mistake causes an outage that
   affects real users mid-conversation.
   `recommendation-service` is also customer-facing but degrades more
   gracefully (a missing recommendation is a worse UX, not a broken
   product, unlike a support bot going silent). The two batch jobs go
   last specifically because a migration mistake there is cheap to recover
   from — a failed nightly run can be re-triggered — which makes them the
   right place to work out any process kinks in the migration approach
   itself before touching anything with real user exposure. This is "start
   with what caused the incident and what's most exposed, end with what's
   safest to get wrong," not a severity ranking applied blindly without
   considering how forgiving each service is of a migration mistake.
