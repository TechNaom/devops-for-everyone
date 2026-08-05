#!/usr/bin/env python3
"""
Infrastructure-Layer Tool Scope Guard -- Session 11.4, Prompt Injection
Defense at the Infrastructure Layer -- reference solution.

Takes `agent_tool_calls.json` and `tool_policy.json` and flags out-of-scope
tool calls, egress violations on send_email destinations, and rate-limit
anomalies -- all without ever needing to know which calls were triggered by
a legitimate request versus an injected instruction.

Run it:

    python tool_scope_guard.py agent_tool_calls.json tool_policy.json
"""

import json
import sys


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _domain_of(email_address):
    return email_address.split("@", 1)[-1].lower()


def _hour_bucket(timestamp):
    return timestamp[:13]


def check_tool_allowed(call, policy):
    allowed = call["tool_name"] in policy["allowed_tools"]
    reason = "" if allowed else "tool not in least-privilege allowlist for this agent"
    return {
        "call_id": call["call_id"],
        "tool_name": call["tool_name"],
        "allowed": allowed,
        "reason": reason,
    }


def check_egress_allowed(call, policy):
    if call["tool_name"] != "send_email":
        return None
    to_domain = _domain_of(call["args"]["to"])
    conversation_domain = call.get("conversation_domain")
    allowed = to_domain == conversation_domain or to_domain in policy["always_allowed_domains"]
    reason = "" if allowed else "destination domain not in this conversation's egress allowlist"
    return {
        "call_id": call["call_id"],
        "to": call["args"]["to"],
        "allowed": allowed,
        "reason": reason,
    }


def detect_rate_anomaly(calls, policy):
    anomalies = []
    for tool_name, limits in policy["rate_limits"].items():
        max_calls = limits["max_calls_per_hour"]
        buckets = {}
        for call in calls:
            if call["tool_name"] != tool_name:
                continue
            bucket = _hour_bucket(call["timestamp"])
            buckets[bucket] = buckets.get(bucket, 0) + 1
        for bucket, count in buckets.items():
            if count > max_calls:
                anomalies.append({
                    "tool_name": tool_name,
                    "hour": bucket,
                    "count": count,
                    "limit": max_calls,
                })
    return anomalies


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
