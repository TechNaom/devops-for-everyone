#!/usr/bin/env python3
"""
Module Interface Contract Checker -- reference solution.

See the starter (codebase/exercises/week-07/session-7.3/contract_checker.py)
for the full problem description. This is the completed version of all four
TODOs.
"""

import json
import sys


TYPE_MAP = {
    "string": str,
    "number": (int, float),
    "bool": bool,
    "list": list,
}


def load_schema(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {var["name"]: var for var in data["variables"]}


def load_call_sites(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _type_matches(value, declared_type):
    expected = TYPE_MAP[declared_type]
    if declared_type == "number":
        # bool is a subclass of int in Python -- True/False must NOT be
        # accepted as a "number", even though isinstance(True, int) is True.
        return isinstance(value, expected) and not isinstance(value, bool)
    if declared_type == "bool":
        return isinstance(value, bool)
    return isinstance(value, expected)


def check_call_site(call_site, schema):
    inputs = call_site["inputs"]

    missing_required = []
    for var_name, spec in schema.items():
        if spec.get("required") and var_name not in inputs:
            missing_required.append(var_name)

    unknown_vars = [key for key in inputs if key not in schema]

    type_mismatches = []
    for key, value in inputs.items():
        if key in schema:
            declared_type = schema[key]["type"]
            if not _type_matches(value, declared_type):
                type_mismatches.append(
                    f"{key} (expected {declared_type}, got {type(value).__name__})"
                )

    valid = not missing_required and not unknown_vars and not type_mismatches

    return {
        "name": call_site["name"],
        "missing_required": missing_required,
        "unknown_vars": unknown_vars,
        "type_mismatches": type_mismatches,
        "valid": valid,
    }


def run_checks(schema_path, call_sites_path):
    schema = load_schema(schema_path)
    call_sites = load_call_sites(call_sites_path)

    results = [check_call_site(cs, schema) for cs in call_sites]

    for result in results:
        status = "VALID" if result["valid"] else "INVALID"
        print(f"--- {result['name']}: {status} ---")
        if result["missing_required"]:
            print(f"  missing_required: {result['missing_required']}")
        if result["unknown_vars"]:
            print(f"  unknown_vars:     {result['unknown_vars']}")
        if result["type_mismatches"]:
            print(f"  type_mismatches:  {result['type_mismatches']}")
        if result["valid"]:
            print("  (all required variables present, no unknown vars, no type mismatches)")

    valid_count = sum(1 for r in results if r["valid"])
    print(f"\n{valid_count}/{len(results)} call sites valid")

    return results


def main():
    if len(sys.argv) != 3:
        print("Usage: python contract_checker.py <module_schema.json> <call_sites.json>")
        sys.exit(1)
    run_checks(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
