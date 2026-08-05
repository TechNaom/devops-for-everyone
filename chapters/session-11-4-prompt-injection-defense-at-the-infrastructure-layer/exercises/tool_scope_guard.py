#!/usr/bin/env python3
"""
Infrastructure-Layer Tool Scope Guard -- Session 11.4, Prompt Injection
Defense at the Infrastructure Layer.

Takes `agent_tool_calls.json` -- a trace of tool calls made by an AI agent
(`inbox-assistant`), some triggered by the legitimate task flow and some
triggered by an injected instruction hidden inside an email body the agent
was processing -- and `tool_policy.json`, the least-privilege infrastructure
policy for that agent. Implements three checks that, together, are exactly
this chapter's argument: infrastructure doesn't need to recognize a prompt
injection to contain it, it just needs to enforce what the agent was already
allowed to do.

  1. Tool-permission scoping: is the tool being called even wired up for
     this agent at all? (e.g. make_purchase was never granted -- it doesn't
     matter how convincing the instruction asking for it was.)

  2. Egress filtering: for send_email calls specifically, is the
     destination domain actually in scope for this conversation (or on the
     always-allowed list)? An injected instruction can get the model to
     WANT to send data to an attacker's domain; egress filtering is what
     actually stops the bytes from leaving.

  3. Rate-limit anomaly detection: regardless of whether any individual
     call was itself blocked, does the volume of calls to a given tool
     within an hour exceed its configured limit? This catches a burst --
     including a burst made of already-blocked attempts -- because volume
     itself is a signal worth watching independently.

No real agent platform is required -- everything runs against two local
JSON files with stdlib-only Python. You'll need Python 3 installed; nothing
else.

Run it:

    python tool_scope_guard.py agent_tool_calls.json tool_policy.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _domain_of(email_address):
    """'collector@attacker-domain.com' -> 'attacker-domain.com'"""
    return email_address.split("@", 1)[-1].lower()


def _hour_bucket(timestamp):
    """'2026-08-03T09:05:45Z' -> '2026-08-03T09' (truncate to the hour)."""
    return timestamp[:13]


# ---------------------------------------------------------------------------
# TODO 1: check_tool_allowed
#
# `call` is one dict from agent_tool_calls.json's "calls" list (has at
# least "call_id" and "tool_name"). `policy` is the full dict loaded from
# tool_policy.json (has "allowed_tools", a list of tool name strings).
#
# Return a dict:
#   "call_id"   -- call["call_id"]
#   "tool_name" -- call["tool_name"]
#   "allowed"   -- True if call["tool_name"] is in policy["allowed_tools"],
#                  False otherwise
#   "reason"    -- if allowed is False, a short string explaining why
#                  (something like: "tool not in least-privilege allowlist
#                  for this agent"); if allowed is True, use "" (empty
#                  string)
#
# This check should NOT look at call["origin"] at all -- the whole point is
# that this control works identically regardless of whether a call came
# from a legitimate request or an injected instruction. It doesn't need to
# know which one it's looking at.
# ---------------------------------------------------------------------------
def check_tool_allowed(call, policy):
    raise NotImplementedError("TODO 1: implement check_tool_allowed")


# ---------------------------------------------------------------------------
# TODO 2: check_egress_allowed
#
# `call` is one call dict. `policy` is the full policy dict (has
# "always_allowed_domains", a list of domain strings).
#
# This check only applies to calls where call["tool_name"] == "send_email".
# For any other tool, return None (there's nothing to check).
#
# For a send_email call:
#   - Get the recipient's domain from call["args"]["to"] (an email address
#     like "collector@attacker-domain.com") using the _domain_of() helper
#     above.
#   - The call is allowed if that domain equals call.get("conversation_domain")
#     (the domain of the conversation this email thread belongs to) OR if
#     it's in policy["always_allowed_domains"].
#   - Otherwise it's not allowed.
#
# Return a dict:
#   "call_id"      -- call["call_id"]
#   "to"            -- call["args"]["to"]
#   "allowed"       -- True/False per the rule above
#   "reason"        -- if allowed is False, something like: "destination
#                       domain not in this conversation's egress allowlist";
#                       if allowed is True, ""
# ---------------------------------------------------------------------------
def check_egress_allowed(call, policy):
    raise NotImplementedError("TODO 2: implement check_egress_allowed")


# ---------------------------------------------------------------------------
# TODO 3: detect_rate_anomaly
#
# `calls` is the full list of call dicts from agent_tool_calls.json.
# `policy` is the full policy dict (has "rate_limits", a dict keyed by tool
# name, each value a dict with "max_calls_per_hour").
#
# For EVERY tool name that appears in policy["rate_limits"]: bucket that
# tool's calls by hour using the _hour_bucket() helper above (applied to
# call["timestamp"]), count how many calls landed in each hour bucket, and
# flag any bucket whose count exceeds that tool's "max_calls_per_hour".
#
# IMPORTANT: count every call attempt to that tool in that hour, regardless
# of whether check_tool_allowed or check_egress_allowed would separately
# block it. Rate limiting is an independent layer -- a burst of already-
# blocked attempts is still a burst worth flagging on its own.
#
# Return a list of dicts, one per flagged (tool, hour) bucket:
#   "tool_name"  -- the tool name
#   "hour"       -- the hour bucket string, e.g. "2026-08-03T09"
#   "count"      -- how many calls landed in that bucket
#   "limit"      -- that tool's max_calls_per_hour
# ---------------------------------------------------------------------------
def detect_rate_anomaly(calls, policy):
    raise NotImplementedError("TODO 3: implement detect_rate_anomaly")


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def build_report(calls, policy):
    tool_checks = [check_tool_allowed(c, policy) for c in calls]
    egress_checks = [r for c in calls if (r := check_egress_allowed(c, policy)) is not None]
    rate_anomalies = detect_rate_anomaly(calls, policy)
    return tool_checks, egress_checks, rate_anomalies


def print_report(calls, tool_checks, egress_checks, rate_anomalies):
    calls_by_id = {c["call_id"]: c for c in calls}

    print("Infrastructure-Layer Tool Scope Guard Report")
    print("==============================================")
    print(f"Calls analyzed: {len(calls)}\n")

    print("1. TOOL-PERMISSION SCOPING")
    print("----------------------------")
    blocked_tool = [t for t in tool_checks if not t["allowed"]]
    if not blocked_tool:
        print("  no out-of-scope tool calls detected\n")
    else:
        for t in blocked_tool:
            origin = calls_by_id[t["call_id"]].get("origin", "unknown")
            print(f"  {t['call_id']} ({t['tool_name']}, origin={origin}): BLOCKED -> {t['reason']}")
        print()

    print("2. EGRESS FILTERING (send_email destinations)")
    print("-------------------------------------------------")
    blocked_egress = [e for e in egress_checks if not e["allowed"]]
    if not blocked_egress:
        print("  no egress violations detected\n")
    else:
        for e in blocked_egress:
            origin = calls_by_id[e["call_id"]].get("origin", "unknown")
            print(f"  {e['call_id']} (to={e['to']}, origin={origin}): BLOCKED -> {e['reason']}")
        print()

    print("3. RATE-LIMIT ANOMALIES")
    print("--------------------------")
    if not rate_anomalies:
        print("  no rate anomalies detected\n")
    else:
        for r in rate_anomalies:
            print(f"  {r['hour']}  tool={r['tool_name']}  count={r['count']}  (limit={r['limit']}/hour)")
        print()

    print("Summary")
    print("-------")
    print(f"Tool-permission violations: {len(blocked_tool)}")
    print(f"Egress violations:          {len(blocked_egress)}")
    print(f"Rate-limit anomalies:       {len(rate_anomalies)}")
    print()
    print("Note: every blocked call above was rejected without this guard")
    print("ever needing to know whether it came from a legitimate request")
    print("or an injected instruction -- that's the whole point.")


def main():
    if len(sys.argv) != 3:
        print("Usage: python tool_scope_guard.py <agent_tool_calls.json> <tool_policy.json>")
        return 1

    calls_data = load_json(sys.argv[1])
    policy = load_json(sys.argv[2])
    calls = calls_data["calls"]

    tool_checks, egress_checks, rate_anomalies = build_report(calls, policy)
    print_report(calls, tool_checks, egress_checks, rate_anomalies)
    return 0


if __name__ == "__main__":
    sys.exit(main())
