#!/usr/bin/env python3
"""
Design Validator: gpu-node-pool Module Interface -- reference solution.

See the starter (../validate_design.py) for the full problem description.
This is the completed version of all four TODOs, run against this same
folder's gpu_node_pool_interface.json and call_sites.json.
"""

import json
import sys


TYPE_MAP = {
    "string": str,
    "number": (int, float),
    "bool": bool,
    "list": list,
}

ENUM_LIKE_VARS = {"gpu_type", "priority_class"}


def _type_matches(value, declared_type):
    expected = TYPE_MAP[declared_type]
    if declared_type == "number":
        return isinstance(value, expected) and not isinstance(value, bool)
    if declared_type == "bool":
        return isinstance(value, bool)
    return isinstance(value, expected)


def load_interface(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["variables"]


def lint_interface(variables):
    issues = []
    seen_names = set()

    for var in variables:
        name = var.get("name", "<unnamed>")

        for required_key in ("name", "type", "required", "description"):
            if required_key not in var:
                issues.append(f"{name}: missing required key '{required_key}'")

        if name in seen_names:
            issues.append(f"{name}: duplicate variable name")
        seen_names.add(name)

        var_type = var.get("type")
        if var_type is not None and var_type not in TYPE_MAP:
            issues.append(f"{name}: unknown type '{var_type}' (expected one of {sorted(TYPE_MAP)})")

        description = var.get("description")
        if not description or not isinstance(description, str) or not description.strip():
            issues.append(f"{name}: description is missing or empty")

        required = var.get("required")
        has_default = "default" in var
        if required is True and has_default:
            issues.append(f"{name}: required=True but also declares a 'default' (contradiction)")
        if required is False and not has_default:
            issues.append(f"{name}: required=False but has no 'default' (optional variable needs one)")

        if name in ENUM_LIKE_VARS:
            validation = var.get("validation")
            if not validation or "allowed_values" not in validation:
                issues.append(f"{name}: enum-like variable missing 'validation.allowed_values'")

    return issues


def check_call_sites(variables, call_sites):
    schema = {var["name"]: var for var in variables}
    results = []

    for call_site in call_sites:
        inputs = call_site["inputs"]

        missing_required = [
            name for name, spec in schema.items()
            if spec.get("required") and name not in inputs
        ]

        unknown_vars = [key for key in inputs if key not in schema]

        type_mismatches = []
        validation_violations = []
        for key, value in inputs.items():
            if key not in schema:
                continue
            spec = schema[key]
            if not _type_matches(value, spec["type"]):
                type_mismatches.append(
                    f"{key} (expected {spec['type']}, got {type(value).__name__})"
                )
                continue  # don't also validation-check a wrong-typed value
            validation = spec.get("validation")
            if validation and "allowed_values" in validation:
                if value not in validation["allowed_values"]:
                    validation_violations.append(
                        f"{key}={value!r} not in allowed_values {validation['allowed_values']}"
                    )

        valid = not (missing_required or unknown_vars or type_mismatches or validation_violations)

        results.append({
            "name": call_site["name"],
            "missing_required": missing_required,
            "unknown_vars": unknown_vars,
            "type_mismatches": type_mismatches,
            "validation_violations": validation_violations,
            "valid": valid,
        })

    return results


def run(interface_path, call_sites_path):
    variables = load_interface(interface_path)
    with open(call_sites_path, "r", encoding="utf-8") as f:
        call_sites = json.load(f)

    lint_issues = lint_interface(variables)
    print("=== Interface lint ===")
    if lint_issues:
        for issue in lint_issues:
            print(f"  ISSUE: {issue}")
    else:
        print("  clean -- no structural issues found")

    print("\n=== Call site checks ===")
    results = check_call_sites(variables, call_sites)
    for result in results:
        status = "VALID" if result["valid"] else "INVALID"
        print(f"--- {result['name']}: {status} ---")
        if result["missing_required"]:
            print(f"  missing_required:       {result['missing_required']}")
        if result["unknown_vars"]:
            print(f"  unknown_vars:           {result['unknown_vars']}")
        if result["type_mismatches"]:
            print(f"  type_mismatches:        {result['type_mismatches']}")
        if result["validation_violations"]:
            print(f"  validation_violations:  {result['validation_violations']}")
        if result["valid"]:
            print("  (all checks passed)")

    valid_count = sum(1 for r in results if r["valid"])
    print(f"\n{valid_count}/{len(results)} call sites valid")

    return lint_issues, results


def main():
    if len(sys.argv) != 3:
        print("Usage: python validate_design.py <gpu_node_pool_interface.json> <call_sites.json>")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
