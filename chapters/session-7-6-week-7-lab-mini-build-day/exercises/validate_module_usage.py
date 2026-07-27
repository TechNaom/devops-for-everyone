#!/usr/bin/env python3
"""validate_module_usage.py -- check every call site of the
gpu-training-pool module against the module's own declared variable
contract, all in one pass, with no real Terraform binary involved.

CONSTRAINT: there is no `terraform` binary available in this environment
(see README.md). A real `terraform plan` would catch most of what this
script catches -- a missing required variable, a value that fails a
`validation` block, an unsupported argument -- immediately, as a hard
error. This script exists to do that same job, offline, by structurally
parsing the actual `.tf` files with regular expressions.

This is deliberately NOT a general HCL parser. It understands exactly
the shapes this exercise's files use: `variable "x" { ... }` blocks with
an optional `default` and an optional `validation { condition = ... }`
containing a `contains([...], var.x)` call, and `module "x" { source =
...; key = value; ... }` call-site blocks with simple literal
arguments. It would not survive a real-world module with nested blocks,
`for_each`, dynamic blocks, or expressions referencing other variables.
That narrowness is a known, accepted trade-off for this exercise, the
same one plan_diff.py (Session 7.2) and contract_checker.py (Session
7.3) already made.

What this script checks, per call site (envs/dev/main.tf,
envs/prod/main.tf), against modules/gpu-training-pool/variables.tf's
contract:

  1. Every required variable (no `default` in the module) is actually
     supplied.
  2. No call site passes an argument the module doesn't declare as a
     variable at all (a silent typo Terraform would otherwise reject as
     "Unsupported argument").
  3. Every literal value supplied for a variable whose `validation`
     block is a `contains([...], var.x)` check is actually one of the
     allowed values (gpu_type, capacity_type, environment).
  4. The three variables that exist specifically to feed mandatory
     cost-attribution tags -- team_name, cost_center, environment -- are
     present at every call site. This is checked both as an instance of
     check #1 (they're required variables) AND called out on its own,
     because "a GPU pool with no traceable cost center" is exactly the
     failure Session 7.5's cost-tagging policy is built to prevent, and
     deserves its own explicit message rather than being buried in a
     generic "missing variable" list.
  5. Every environment's backend.tf uses a DIFFERENT state `key` in the
     SAME bucket and lock table -- Session 7.4's "separate state files
     per environment" strategy, checked mechanically instead of assumed.

Usage:
    python validate_module_usage.py [root_dir]

If no directory is given, the current directory is used. Expects
`modules/gpu-training-pool/variables.tf` and `envs/<name>/main.tf` (plus
`envs/<name>/backend.tf`) underneath it. Exits 0 if every check passes,
1 otherwise.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Narrow, exercise-specific HCL-ish parsing helpers
# ---------------------------------------------------------------------------

def read_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"ERROR: could not find {path}")
        sys.exit(2)


def _block_body(text: str, open_brace_index: int) -> tuple[str, int]:
    """Given the index of a block's opening '{', return (body, end_index)
    using simple depth counting. Not a real HCL parser -- doesn't handle
    braces inside string literals, which none of this exercise's files
    happen to contain."""
    depth = 1
    i = open_brace_index + 1
    while i < len(text) and depth > 0:
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
        i += 1
    return text[open_brace_index + 1:i - 1], i


def parse_variable_contract(variables_tf_text: str) -> dict[str, dict[str, Any]]:
    """Return {var_name: {"required": bool, "allowed_values": list|None}}
    for every `variable "x" { ... }` block."""
    contract: dict[str, dict[str, Any]] = {}
    for match in re.finditer(r'variable\s+"([\w-]+)"\s*{', variables_tf_text):
        name = match.group(1)
        body, _ = _block_body(variables_tf_text, match.end() - 1)

        required = "default" not in re.sub(r'#.*', '', body) or not re.search(
            r'^\s*default\s*=', body, re.MULTILINE
        )
        # More precisely: required means no top-level `default = ...` line.
        required = re.search(r'^\s*default\s*=', body, re.MULTILINE) is None

        allowed_values = None
        contains_match = re.search(
            r'contains\(\s*\[([^\]]*)\]\s*,\s*var\.' + re.escape(name) + r'\s*\)',
            body,
        )
        if contains_match:
            raw_list = contains_match.group(1)
            allowed_values = [
                v.strip().strip('"') for v in raw_list.split(",") if v.strip()
            ]

        contract[name] = {"required": required, "allowed_values": allowed_values}
    return contract


def parse_module_call(main_tf_text: str) -> dict[str, Any] | None:
    """Find the first `module "x" { ... }` block and return
    {"name": str, "inputs": {key: raw_literal_value_string}}. Only
    handles simple `key = "string"` / `key = number` arguments -- exactly
    what this exercise's call sites use."""
    match = re.search(r'module\s+"([\w-]+)"\s*{', main_tf_text)
    if not match:
        return None
    module_name = match.group(1)
    body, _ = _block_body(main_tf_text, match.end() - 1)

    inputs: dict[str, str] = {}
    for line in body.splitlines():
        line = re.sub(r'#.*$', '', line).strip()
        if not line or line.startswith("source"):
            continue
        kv = re.match(r'^(\w+)\s*=\s*"([^"]*)"\s*$', line)
        if kv:
            inputs[kv.group(1)] = kv.group(2)
            continue
        kv_num = re.match(r'^(\w+)\s*=\s*(-?\d+(?:\.\d+)?)\s*$', line)
        if kv_num:
            inputs[kv_num.group(1)] = kv_num.group(2)
    return {"name": module_name, "inputs": inputs}


def parse_backend_key(backend_tf_text: str) -> dict[str, str]:
    """Pull bucket / key / dynamodb_table out of a `backend "s3" { ... }`
    block -- just the three fields this exercise's checks care about."""
    fields = {}
    for field in ("bucket", "key", "dynamodb_table"):
        m = re.search(rf'{field}\s*=\s*"([^"]*)"', backend_tf_text)
        if m:
            fields[field] = m.group(1)
    return fields


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

COST_ATTRIBUTION_VARS = ["team_name", "cost_center", "environment"]


def check_required_variables_present(
    contract: dict[str, Any], call_sites: dict[str, dict[str, Any]]
) -> tuple[bool, list[str]]:
    problems = []
    for env_name, call in call_sites.items():
        supplied = set(call["inputs"].keys())
        for var_name, meta in contract.items():
            if meta["required"] and var_name not in supplied:
                problems.append(
                    f"envs/{env_name}/main.tf: module \"{call['name']}\" does "
                    f"not supply required variable \"{var_name}\". A real "
                    f"`terraform plan` would fail immediately with "
                    f"\"Missing required argument\"."
                )
    return (len(problems) == 0, problems)


def check_no_unknown_variables(
    contract: dict[str, Any], call_sites: dict[str, dict[str, Any]]
) -> tuple[bool, list[str]]:
    problems = []
    known = set(contract.keys())
    for env_name, call in call_sites.items():
        for key in call["inputs"]:
            if key not in known:
                problems.append(
                    f"envs/{env_name}/main.tf: module \"{call['name']}\" "
                    f"passes \"{key}\", which is not declared as a variable "
                    f"anywhere in modules/gpu-training-pool/variables.tf. A "
                    f"real `terraform plan` would reject this as an "
                    f"\"Unsupported argument\"."
                )
    return (len(problems) == 0, problems)


def check_values_within_allowed_sets(
    contract: dict[str, Any], call_sites: dict[str, dict[str, Any]]
) -> tuple[bool, list[str]]:
    problems = []
    for env_name, call in call_sites.items():
        for key, value in call["inputs"].items():
            meta = contract.get(key)
            if not meta or meta["allowed_values"] is None:
                continue
            if value not in meta["allowed_values"]:
                problems.append(
                    f"envs/{env_name}/main.tf: module \"{call['name']}\" sets "
                    f"{key} = \"{value}\", which is not one of the module's "
                    f"allowed values ({', '.join(meta['allowed_values'])}). "
                    f"The module's own validation block would reject this at "
                    f"`terraform plan` time."
                )
    return (len(problems) == 0, problems)


def check_cost_attribution_tags_present(
    call_sites: dict[str, dict[str, Any]]
) -> tuple[bool, list[str]]:
    """The check this session is built around: every call site must supply
    every variable that feeds a mandatory cost-attribution tag. This
    overlaps with check_required_variables_present by design -- these
    three variables ARE required -- but gets its own explicit message
    because "untraceable GPU spend" is a specific, named failure mode
    (Session 7.5), not just a generic missing-argument error."""
    problems = []
    for env_name, call in call_sites.items():
        missing = [v for v in COST_ATTRIBUTION_VARS if v not in call["inputs"]]
        if missing:
            problems.append(
                f"envs/{env_name}/main.tf: missing cost-attribution "
                f"variable(s) {missing} -- this pool would be provisioned "
                f"with no way to trace its spend back to a team, cost "
                f"center, or environment. This is exactly the failure "
                f"Session 7.5's mandatory cost-tagging policy exists to "
                f"prevent, and it's caught here, structurally, instead of "
                f"depending on someone noticing an untagged resource in a "
                f"cloud bill weeks later."
            )
    return (len(problems) == 0, problems)


def check_instance_count_bounds(
    call_sites: dict[str, dict[str, Any]]
) -> tuple[bool, list[str]]:
    problems = []
    for env_name, call in call_sites.items():
        raw = call["inputs"].get("instance_count")
        if raw is None:
            continue
        try:
            value = int(raw)
        except ValueError:
            problems.append(
                f"envs/{env_name}/main.tf: instance_count = \"{raw}\" is not "
                f"a whole number."
            )
            continue
        if not (1 <= value <= 64):
            problems.append(
                f"envs/{env_name}/main.tf: instance_count = {value} is "
                f"outside the module's allowed range (1-64)."
            )
    return (len(problems) == 0, problems)


def check_backends_use_distinct_keys(
    backends: dict[str, dict[str, str]]
) -> tuple[bool, list[str]]:
    """Session 7.4's 'separate state files per environment' strategy,
    checked mechanically: every environment's backend.tf must point at
    the same shared bucket/lock table (so the team's state truly is
    centrally managed) but a DIFFERENT state key (so no two environments'
    applies can ever collide over the same state, and a lock held for
    dev's key can never block prod's)."""
    problems = []
    keys_seen: dict[str, str] = {}
    buckets = {info.get("bucket") for info in backends.values() if info.get("bucket")}
    tables = {
        info.get("dynamodb_table") for info in backends.values()
        if info.get("dynamodb_table")
    }
    if len(buckets) > 1:
        problems.append(
            f"envs/*/backend.tf disagree on which S3 bucket holds state: "
            f"{sorted(buckets)}. All environments should share one state "
            f"bucket, distinguished only by key."
        )
    if len(tables) > 1:
        problems.append(
            f"envs/*/backend.tf disagree on which DynamoDB table provides "
            f"locking: {sorted(tables)}. All environments should share one "
            f"lock table."
        )
    for env_name, info in backends.items():
        key = info.get("key")
        if not key:
            problems.append(f"envs/{env_name}/backend.tf has no `key` set.")
            continue
        if key in keys_seen:
            problems.append(
                f"envs/{env_name}/backend.tf and envs/{keys_seen[key]}/"
                f"backend.tf both use state key \"{key}\" -- two "
                f"environments sharing one state key means one environment's "
                f"apply can read, lock, and overwrite the other's state."
            )
        else:
            keys_seen[key] = env_name
    return (len(problems) == 0, problems)


CHECKS = [
    ("Every required variable is supplied at every call site", check_required_variables_present, True),
    ("No call site passes a variable the module doesn't declare", check_no_unknown_variables, True),
    ("Every literal value is within the module's allowed sets (gpu_type, capacity_type, environment)", check_values_within_allowed_sets, True),
    ("Every call site supplies all three mandatory cost-attribution variables", check_cost_attribution_tags_present, False),
    ("instance_count is within the module's allowed range at every call site", check_instance_count_bounds, False),
]


def main() -> int:
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    variables_tf_path = root / "modules" / "gpu-training-pool" / "variables.tf"
    envs_dir = root / "envs"

    if not variables_tf_path.is_file():
        print(f"ERROR: could not find {variables_tf_path}")
        return 2
    if not envs_dir.is_dir():
        print(f"ERROR: could not find {envs_dir}")
        return 2

    contract = parse_variable_contract(read_file(variables_tf_path))

    call_sites: dict[str, dict[str, Any]] = {}
    backends: dict[str, dict[str, str]] = {}
    for env_dir in sorted(p for p in envs_dir.iterdir() if p.is_dir()):
        main_tf = env_dir / "main.tf"
        backend_tf = env_dir / "backend.tf"
        if main_tf.is_file():
            call = parse_module_call(read_file(main_tf))
            if call:
                call_sites[env_dir.name] = call
        if backend_tf.is_file():
            backends[env_dir.name] = parse_backend_key(read_file(backend_tf))

    print(f"Loaded module contract: {len(contract)} declared variable(s) "
          f"from {variables_tf_path}.")
    print(f"Loaded {len(call_sites)} call site(s): {', '.join(sorted(call_sites))}")
    print(f"Loaded {len(backends)} backend config(s): {', '.join(sorted(backends))}\n")

    overall_ok = True

    for label, fn, needs_contract in CHECKS:
        ok, problems = fn(contract, call_sites) if needs_contract else fn(call_sites)
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] {label}")
        for p in problems:
            print(f"           {p}")
        if not ok:
            overall_ok = False

    ok, problems = check_backends_use_distinct_keys(backends)
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] Every environment's backend.tf uses a distinct state key in a shared bucket/lock table")
    for p in problems:
        print(f"           {p}")
    if not ok:
        overall_ok = False

    print()
    if overall_ok:
        print("RESULT: PASS -- every call site satisfies the module's "
              "variable contract, every mandatory cost-attribution tag is "
              "traceable, and state is correctly scoped per environment. "
              "This is NOT a substitute for `terraform plan` against a real "
              "provider -- it cannot tell you whether the cloud API will "
              "actually accept these values, whether the S3 bucket/DynamoDB "
              "table in backend.tf actually exist or are reachable, or "
              "whether your cloud account actually has spot capacity for "
              "the requested gpu_type.")
    else:
        print("RESULT: FAIL -- one or more checks failed. Fix the issues "
              "above before treating this module usage as done.")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
