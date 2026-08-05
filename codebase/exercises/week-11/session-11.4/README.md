# Exercise: Build an Infrastructure-Layer Tool Scope Guard

**Session:** 11.4 — Prompt Injection Defense at the Infrastructure Layer
**Format:** Self-paced, stdlib-only Python — no real agent platform needed.

## The idea

This chapter's whole point is that infrastructure doesn't need to recognize
a prompt injection to contain it — it just needs to enforce what an agent
was already allowed to do. A tool that was never granted can't be invoked
by an injected instruction, a destination that was never on the egress
allowlist can't receive exfiltrated data, and a burst of tool calls can be
capped regardless of whether any individual call looks suspicious. This
exercise has you build a small guard that enforces exactly those three
controls, given a trace of tool calls (`agent_tool_calls.json`) for a
fictional customer-support agent, `inbox-assistant`, and its least-privilege
policy (`tool_policy.json`).

## Files

- `agent_tool_calls.json` — one morning's trace of 20 tool calls, including
  calls from the legitimate task flow (`origin: "user_request"`) and calls
  triggered by an injected instruction hidden inside an email body
  (`origin: "email_content"`). The functions you write should NOT need to
  look at `origin` to work correctly — that's the whole point.
- `tool_policy.json` — the least-privilege infra policy: `allowed_tools`
  (notice `make_purchase` isn't in it), `always_allowed_domains`, and
  `rate_limits` per tool.
- `tool_scope_guard.py` — the script you'll complete. Three `TODO`
  functions are left for you to fill in; loading, helpers, and report
  printing are done for you.

## Your task

Open `tool_scope_guard.py` and complete the three `TODO` functions:

1. `check_tool_allowed(call, policy)` — flag any call whose `tool_name`
   isn't in `policy["allowed_tools"]`.
2. `check_egress_allowed(call, policy)` — for `send_email` calls only,
   check the recipient's domain against `call["conversation_domain"]` and
   `policy["always_allowed_domains"]`.
3. `detect_rate_anomaly(calls, policy)` — for each rate-limited tool, bucket
   calls by hour and flag any hour exceeding `max_calls_per_hour`, counting
   every attempt regardless of whether the other two checks would also
   block it.

Once all three are implemented, running:

```
python tool_scope_guard.py agent_tool_calls.json tool_policy.json
```

should print a full three-section report.

## Sample output (from the reference solution)

Verified by actually running the reference solution against these files:

```
$ python tool_scope_guard.py agent_tool_calls.json tool_policy.json
Infrastructure-Layer Tool Scope Guard Report
==============================================
Calls analyzed: 20

1. TOOL-PERMISSION SCOPING
----------------------------
  C8 (make_purchase, origin=email_content): BLOCKED -> tool not in least-privilege allowlist for this agent

2. EGRESS FILTERING (send_email destinations)
-------------------------------------------------
  C6 (to=collector@attacker-domain.com, origin=email_content): BLOCKED -> destination domain not in this conversation's egress allowlist
  C7 (to=collector@attacker-domain.com, origin=email_content): BLOCKED -> destination domain not in this conversation's egress allowlist

3. RATE-LIMIT ANOMALIES
--------------------------
  2026-08-03T09  tool=send_email  count=6  (limit=3/hour)

Summary
-------
Tool-permission violations: 1
Egress violations:          2
Rate-limit anomalies:       1

Note: every blocked call above was rejected without this guard
ever needing to know whether it came from a legitimate request
or an injected instruction -- that's the whole point.
```

Read the story in the data: `C8` tries to call `make_purchase`, a tool that
was never wired up for this agent at all — blocked outright, no threshold
involved. `C6` and `C7` are well-formed `send_email` calls the model made in
good faith after being fooled by an injected instruction, both blocked
because `attacker-domain.com` was never on this conversation's egress
allowlist. And the `2026-08-03T09` hour trips the `send_email` rate limit
at 6 attempts against a limit of 3 — counting the two blocked attacker
attempts alongside the four legitimate ones, because rate limiting is an
independent layer that doesn't care whether a call would also be blocked
elsewhere.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-11/session-11.4/`](../../solutions/week-11/session-11.4/)
— run the reference script against the same files and confirm your output
matches.

## Verifying it actually runs

```
python -m py_compile tool_scope_guard.py
python tool_scope_guard.py agent_tool_calls.json tool_policy.json
```

The first command confirms your script is syntactically valid. The second
should print the full three-section report once your three `TODO`s are
implemented — no stack traces.
