# Solution: Infrastructure-Layer Tool Scope Guard

## The three functions, and what each one does

| Function | What it returns | Where the logic lives |
|---|---|---|
| `check_tool_allowed(call, policy)` | A dict per call | `True` if `call["tool_name"]` is in `policy["allowed_tools"]`, `False` otherwise — and it never looks at `call["origin"]`, because the whole point of this control is that it works identically regardless of where the call came from. |
| `check_egress_allowed(call, policy)` | A dict per `send_email` call, `None` for any other tool | Extracts the recipient's domain from `call["args"]["to"]`, and allows it only if that domain matches `call["conversation_domain"]` or appears in `policy["always_allowed_domains"]`. |
| `detect_rate_anomaly(calls, policy)` | A list of flagged (tool, hour) buckets | Buckets every call to each rate-limited tool by hour (truncating the ISO timestamp), and flags any bucket whose count exceeds that tool's `max_calls_per_hour` — counting every attempt, including ones that were separately blocked by the other two checks. |

## Sample input / output

Given this repo's `agent_tool_calls.json` — one morning's trace of 20 tool
calls for `inbox-assistant` — and `tool_policy.json`:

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

## Why each result comes out the way it does

- **C8, `make_purchase` — blocked outright, and it never had a chance.**
  `make_purchase` isn't in `inbox-assistant`'s `allowed_tools` at all. It
  doesn't matter that the injected instruction (`origin: "email_content"`)
  asked for it convincingly — there was no tool wired up to invoke, so this
  is this chapter's highest-leverage control working exactly as designed:
  not by recognizing the attack, but because the attack surface simply
  wasn't there.
- **C6 and C7, `send_email` to `attacker-domain.com` — the model was fully
  fooled, and it didn't matter.** Both calls are well-formed, legitimate-
  looking `send_email` invocations from the model's own point of view; the
  model genuinely believed it was following a valid instruction. Egress
  filtering rejects both because `attacker-domain.com` was never on this
  conversation's allowlist (the real conversation domain is
  `acme-customer.com`) and isn't in `always_allowed_domains` either. This is
  the exact shape of the chapter's worked incident: containment came from
  where the model was allowed to send data, not from detecting the trick.
- **`send_email`, hour `2026-08-03T09` — a rate anomaly on top of the other
  two, and it counts the blocked attempts too.** Six `send_email` attempts
  land in that single hour (`C3, C6, C7, C11, C14, C17`) against a limit of
  3/hour — including the two attacker-triggered attempts that were already
  rejected by egress filtering. That's deliberate: rate limiting is an
  independent layer that doesn't care whether an individual call would also
  be blocked elsewhere. A burst is worth flagging on its own, because a
  different attacker payload might not trip egress filtering at all (e.g. an
  injection that tries to spam a domain that IS on the allowlist), and the
  rate limit is what would still catch that case.
- **The other 17 calls — all pass every check, and correctly so.** The
  legitimate acknowledgment emails (`C3, C11, C14, C17, C20`) each go to the
  domain their own conversation belongs to, `read_email`/`summarize` are
  both in scope, and no other hour bucket for any tool exceeds its limit.
  A guard that blocked these too wouldn't be least-privilege, it would just
  be broken.

## Verifying this script and its data

```
python -m py_compile tool_scope_guard.py
python tool_scope_guard.py ../agent_tool_calls.json ../tool_policy.json
```

Both commands were run against this solution (from inside this `solution/`
directory) to produce the output above verbatim.
