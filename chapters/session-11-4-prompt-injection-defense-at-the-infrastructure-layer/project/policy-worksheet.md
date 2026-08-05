# Policy Worksheet: The Complete Infrastructure-Layer Defense Policy for AgentOps

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `policy-solution.md` once you've made a genuine attempt.

## Part 1 — A control, configuration, and severity tier for each incident

For each incident from `incident_history.json`, decide: which specific
infra-layer control (from Session 11.4's four categories — tool-permission
scoping, egress filtering, rate limiting, sandboxing + anomaly logging)
would have caught or prevented it, what configuration you'd set, and
whether the enforcement should be **BLOCK** (the action never happens),
**ALERT** (the action is allowed but logged and someone is notified), or
**RATE_LIMIT** (capped, not fully blocked) — and justify the tier, not just
the configuration.

| Incident | Control that would have caught it | Configuration | BLOCK / ALERT / RATE_LIMIT | Why |
|---|---|---|---|---|
| INC-1: recruiting agent bought ad credits | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-2: support agent emailed a competitor | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-3: research agent ran up a 40,000-call API bill | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |
| INC-4: code agent ran an untrusted fetched script | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ | ___FILL_ME___ |

## Part 2 — General rules, not just these four incidents

A policy that only covers these four specific incidents is useless the
moment a *different* one shows up on a *different* agent next quarter.
State a general rule for each control category:

1. **Tool-permission scoping / default provisioning** — rule:
   ___FILL_ME___. Should a shared default template keep granting a wide
   tool set to every new agent "in case it's useful," or should the default
   grant nothing and require each team to explicitly request what their
   agent's task actually needs? Justify your choice using INC-1.
2. **Egress filtering** — rule: ___FILL_ME___. Should egress allowlists be
   configured per-agent, per-conversation (like the lesson's
   `inbox-assistant` example), or globally for the whole platform? Justify
   using INC-2 — what would each option have done differently for that
   incident?
3. **Rate limiting** — rule: ___FILL_ME___. Given that INC-3 was caught only
   by a monthly invoice, what would a live, per-tool rate limit actually
   need to alert on, and should breaching it BLOCK further calls
   immediately or just ALERT while still capping volume? Justify using
   INC-3, and explain concretely why this control is simultaneously a
   security control and a cost control.
4. **Sandboxing untrusted content + anomalous tool-call-pattern logging** —
   rule: ___FILL_ME___. INC-4 wasn't caught by any threshold-based check —
   it was an agent doing something it had simply never done before. What
   would you actually build to catch "this agent's call sequence just
   changed shape," given that this control doesn't reduce to a single
   number the way the other three mostly do?

## Part 3 — How this relates to the application layer, and to Session 11.5

Answer, in a few sentences each:

1. In every one of these four incidents, some application-layer defense
   (system-prompt hardening, at minimum) existed and failed to stop the
   injection from succeeding at the model layer. Does that mean the
   application-layer work was worthless? What's the honest relationship
   between "the app layer will sometimes fail" and "therefore we build the
   infra layer" — is the infra layer a replacement for app-layer defenses,
   or something else?
2. INC-3 is explicitly both a security incident and a cost incident — the
   same runaway tool-call loop that represents an infra failure also
   represents the exact kind of problem Session 11.5 (FinOps for AI) is
   about. If you were designing AgentOps's rate-limiting policy specifically
   to also serve as a FinOps control, what would you want it to report or
   alert on that a purely security-focused rate limit might not bother
   with?
