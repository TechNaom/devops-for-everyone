# Policy Worksheet: Scaling a Landing Zone from 3 to 30 AI Teams

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — OU structure for 30 teams sharing GPU capacity

List the Organizational Units your landing zone needs once there are 30 AI
teams, not 3. For each OU, state what kind of account belongs in it and
why.

| OU | What goes in it | Why this needs to be its own OU |
|---|---|---|
| Production | ___FILL_ME___ | ___FILL_ME___ |
| Sandbox | ___FILL_ME___ | ___FILL_ME___ |
| SharedServices | ___FILL_ME___ | ___FILL_ME___ |
| ___FILL_ME___ (name your GPU-related OU) | ___FILL_ME___ | ___FILL_ME___ |

Specifically address: should each of the 30 teams get its own individual
GPU account, or should GPU capacity live in a smaller number of shared
accounts multiple teams draw from? Justify your choice using the pooling
argument from Sub-topic 4 of the lesson.

## Part 2 — Guardrail-per-OU policy

For each OU from Part 1, state which guardrails it requires and why that
level of strictness fits what the OU is actually for. Use this chapter's
three reasons against one shared account (blast radius, billing,
compliance) to justify at least one guardrail choice per OU.

| OU | Required guardrails | Why this level, not stricter or looser |
|---|---|---|
| Production | ___FILL_ME___ | ___FILL_ME___ |
| Sandbox | ___FILL_ME___ | ___FILL_ME___ |
| SharedServices | ___FILL_ME___ | ___FILL_ME___ |
| Your GPU OU | ___FILL_ME___ | ___FILL_ME___ |

## Part 3 — Account-vending SLA

1. What is your published turnaround-time target for a legitimate new
   sandbox-account request? ___FILL_ME___ Justify it against a concrete
   deadline pressure a team might realistically face.
2. What is your published turnaround-time target for a legitimate
   GPU-capacity request into the shared GPU OU specifically? Should it be
   the same as a plain sandbox-account request, faster, or slower — and
   why? ___FILL_ME___
3. What happens when a request can't be met inside the SLA — is there an
   escalation path, and does it still go through the landing zone (keeping
   guardrails and logging intact) or does missing the SLA mean a team is
   expected to wait indefinitely? ___FILL_ME___ (Hint: an SLA that's
   routinely missed with no escalation path is worse than no SLA at all —
   it trains teams to stop trusting the sanctioned process specifically
   because it publicly promised something it doesn't deliver.)
4. How would you actually verify, on an ongoing basis, that the SLA is
   being met — not just published and forgotten? ___FILL_ME___

## Part 4 — The shadow account that already exists

`current_account_configs.json` already contains one shadow account:
`team-charlie-personal-gpu-demo`, created because the sanctioned process
was too slow for a real deadline.

1. What should happen to that account right now — today, before the
   30-team scale-up even begins? ___FILL_ME___ Consider: should it be
   deleted immediately, migrated into the landing zone, or something else,
   and what would you need to know before deciding?
2. Is disciplining the individual who created it the right response? Why
   or why not, given this chapter's argument that shadow AI is a governance
   failure rather than a technology failure? ___FILL_ME___
3. What is the single most convincing piece of evidence you'd bring to
   leadership to justify investing platform-team time in a faster
   account-vending pipeline, rather than just telling teams "don't do
   that" going forward? ___FILL_ME___
