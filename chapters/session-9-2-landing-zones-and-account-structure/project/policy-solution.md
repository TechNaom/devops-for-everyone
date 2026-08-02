# Policy Solution: Scaling a Landing Zone from 3 to 30 AI Teams

This is a reference — full reasoning, not just a table. Real teams could
land on different specific SLA numbers or OU names; what should match is
the *shape* of the reasoning: GPU capacity gets pooled rather than
fragmented per-team, guardrail strictness tracks what each OU is actually
for, and an account-vending SLA is treated as a governance requirement in
its own right, not an afterthought behind the guardrails.

## Part 1 — OU structure for 30 teams sharing GPU capacity

| OU | What goes in it | Why this needs to be its own OU |
|---|---|---|
| Production | Customer-facing services, including any model-serving endpoints handling real traffic. | Production needs the strictest, most disruptive controls (mandatory MFA, no direct console access, change approval) — bundling it with anything else forces every other account to inherit that friction or forces production to give it up. |
| Sandbox | One account per team for general, non-GPU experimentation — application code, prototypes, internal tools. | Needs to stay lightweight and fast to provision; this is where most of the 30 teams' day-to-day work happens, and heavy friction here would be paid 30 times over for no safety benefit. |
| SharedServices | Centralized logging, DNS, and network hub accounts; the account-vending pipeline's own infrastructure. | Few teams need direct access at all, and a compromise here has outsized blast radius across every spoke account depending on it — deserves its own tight guardrails independent of Production's or Sandbox's. |
| GPUTraining | A small number of shared GPU-capacity accounts (not one per team) that teams request time in, pooling quota. | GPU quota fragmented across 30 individual per-team accounts is quota that's frequently too small, per team, to run a real training job — pooling it in a handful of shared accounts lets teams actually burst into usable capacity when they need it, which is the argument from Sub-topic 4 applied directly. |

**Should each team get its own GPU account?** No. The pooling argument
means the opposite of the Sandbox pattern is correct here: rather than 30
small, mostly-idle individual GPU allocations, a small number of shared
`GPUTraining` accounts (perhaps 2-4, split by region or hardware
generation rather than by team) let teams draw from a common pool sized to
actually run real training jobs, coordinated by a scheduling or
reservation process rather than by account boundary. The trade is that a
per-account cost report no longer cleanly attributes GPU spend to one
team — Part 2 has to account for that with tagging or an internal
chargeback mechanism inside the shared GPU account, since the whole point
of pooling is deliberately giving up the clean per-account billing
boundary the rest of the landing zone relies on.

## Part 2 — Guardrail-per-OU policy

| OU | Required guardrails | Why this level |
|---|---|---|
| Production | `mfa_enforced`, `centralized_logging`, `no_direct_console_access`, required change-approval | Compliance and control isolation (this chapter's Reason 3) — production serves real users, so its controls need to be maximal even though that friction would be intolerable if forced onto every sandbox account too. |
| Sandbox | `centralized_logging` only | Blast radius here is already small (per-team account boundary contains it, per Reason 1), and this OU's whole value is staying fast for 30 teams doing routine experimentation — logging is kept as the one non-negotiable, since an incident with zero visibility is still a real cost even in a low-stakes account. |
| SharedServices | `mfa_enforced`, `centralized_logging`, tightly restricted access list | Blast-radius argument again, but inverted: a compromise here can reach every spoke account depending on the hub, so the guardrail bar has to be closer to Production's despite SharedServices not directly serving customer traffic. |
| GPUTraining | `mfa_enforced`, `centralized_logging`, `no_direct_console_access`, `network_isolated` | GPU accounts often carry proprietary model weights and training data shared across multiple teams' workloads on the same account — the billing-attribution simplicity Reason 2 usually provides is already given up by pooling, so the compliance guardrails need to compensate by being some of the strictest in the whole landing zone, not the loosest. |

## Part 3 — Account-vending SLA

1. **Sandbox account request: 1 business day.** A team blocked on getting
   a basic sandbox account for routine work is the most common, lowest-risk
   request type, and a same-or-next-day turnaround is fast enough that
   almost no realistic deadline pressure would make going around it look
   attractive — creating an unauthorized account by hand isn't actually
   faster than a 1-day automated pipeline once the pipeline is real.
2. **GPU-capacity request into the shared GPUTraining OU: 3 business days,
   not the same as a plain sandbox request.** GPU capacity is scarcer and
   involves a real scheduling/reservation decision (which shared account,
   how much quota, for how long) that a plain sandbox account doesn't — but
   3 days is still dramatically faster than the 3-week timeline in this
   session's worked scenario that produced a real shadow account.
   Reasoning explicitly slower than Sandbox but fast enough to remain
   competitive with "just create an account myself" is the actual design
   target, not "as fast as technically possible regardless of what it
   costs to properly review."
3. **Escalation path: yes, and it stays inside the landing zone.** If a
   request can't be met inside the SLA (e.g., genuinely insufficient GPU
   capacity org-wide, not just a slow approval queue), there's a named
   escalation contact and a same-day acknowledgment even if the underlying
   capacity problem takes longer to solve — the team requesting it should
   never be left wondering whether the request went anywhere. Critically,
   escalation still goes through the vending pipeline (get a temporary
   allocation from a different shared account, or a smaller-than-requested
   grant with a follow-up date) rather than "wait indefinitely or take
   matters into your own hands," because the second option is exactly what
   produced the shadow account this scenario is built around.
4. **Verifying the SLA holds:** track actual request-to-fulfillment time
   for every vending request as a real metric, published somewhere visible
   (not just measured internally and never revisited), and treat a
   pattern of missed SLAs as itself a landing-zone incident worth
   investigating — the same way a security guardrail violation would be.
   An SLA nobody measures is a promise, not a policy.

## Part 4 — The shadow account that already exists

1. **What happens to `team-charlie-personal-gpu-demo` right now:**
   inventory what's actually running on it (data, workloads, whether the
   demo is still live), then migrate anything still needed into a properly
   vended account in the new `GPUTraining` OU, and decommission the
   personal-card account once migration is confirmed complete — not
   delete-on-sight, which risks losing something nobody documented, and not
   leave-it-alone-forever, which just makes it a permanent gap in the
   landing zone's coverage.
2. **Is disciplining the individual the right response? No, not as the
   primary response.** Consistent with this chapter's argument that shadow
   AI is a governance failure, not a technology failure: the person who
   created this account was responding rationally to a three-week process
   against a five-day deadline. Punishing them (without also fixing the
   process) teaches the org's other 29 teams to hide their own workarounds
   better, not to stop needing them — the underlying incentive that
   produced this account is completely untouched by disciplining one
   person for the specific instance that happened to get caught.
3. **The most convincing evidence for leadership:** the actual dollar cost
   and risk exposure of *this one already-discovered incident* — no
   centralized logging, no network isolation, model-adjacent workloads
   running on an account outside every guardrail the org has, discovered
   only by accident during an expense review — paired with the honest
   question this chapter's worked scenario raises directly: how many other
   teams did the same thing and simply haven't been caught yet. A concrete,
   already-real incident is far more persuasive for budget and headcount
   than a hypothetical "this could happen" argument, precisely because it
   already did.
