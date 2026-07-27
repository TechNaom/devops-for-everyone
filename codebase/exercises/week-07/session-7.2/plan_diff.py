#!/usr/bin/env python3
"""plan_diff.py -- a mini `terraform plan` simulator for this exercise.

CONSTRAINT: There is no real `terraform` binary available in this
environment, so this script does NOT call Terraform at all. Instead it:

  1. Structurally parses main.tf and variables.tf with regular expressions
     (this is a deliberately narrow, exercise-specific parser -- it is NOT
     a general HCL parser, and would not survive a real-world config with
     nested blocks, expressions, or functions). It is enough to check the
     one resource block this exercise cares about.
  2. Checks that every argument aws_instance.gpu_trainer requires in this
     exercise (ami, instance_type) is actually present, resolving simple
     `var.X` references against variables.tf's declared defaults.
  3. Loads state.json -- a hand-written stand-in for what a real
     `terraform show -json` would report as currently applied -- and
     diffs the resolved, desired attributes against it, printing a
     plan-style summary (+ create, ~ update in place, -/+ forces
     replacement) the same way `terraform plan` would.

Usage:
    python plan_diff.py [main_tf] [variables_tf] [state_json]

All three arguments are optional; they default to main.tf, variables.tf,
and state.json in the current directory.
"""

import json
import re
import sys

# Attributes aws_instance.gpu_trainer must supply somewhere in this
# exercise's main.tf, either as a literal or a `var.X` reference.
REQUIRED_ARGS = ["ami", "instance_type"]

# Attributes that -- on a real AWS provider -- cannot be changed on a
# running EC2 instance and force Terraform to destroy and recreate it.
FORCES_REPLACEMENT = {"ami", "instance_type"}


def read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f"ERROR: could not find {path}")
        sys.exit(1)


def parse_variable_defaults(variables_tf_text):
    """Return {var_name: default_value_or_None} for each `variable "x" {...}` block."""
    defaults = {}
    # Find each variable block by name, then look for a default inside it.
    for match in re.finditer(r'variable\s+"([\w-]+)"\s*{', variables_tf_text):
        name = match.group(1)
        block_start = match.end()
        # Find the matching closing brace by simple depth counting.
        depth = 1
        i = block_start
        while i < len(variables_tf_text) and depth > 0:
            if variables_tf_text[i] == "{":
                depth += 1
            elif variables_tf_text[i] == "}":
                depth -= 1
            i += 1
        block_body = variables_tf_text[block_start:i]
        default_match = re.search(r'default\s*=\s*"([^"]*)"', block_body)
        defaults[name] = default_match.group(1) if default_match else None
    return defaults


def parse_resource_block(main_tf_text, resource_type, resource_name):
    pattern = rf'resource\s+"{resource_type}"\s+"{resource_name}"\s*{{'
    match = re.search(pattern, main_tf_text)
    if not match:
        print(f"ERROR: could not find resource \"{resource_type}\" \"{resource_name}\" in main.tf")
        sys.exit(1)

    depth = 1
    i = match.end()
    while i < len(main_tf_text) and depth > 0:
        if main_tf_text[i] == "{":
            depth += 1
        elif main_tf_text[i] == "}":
            depth -= 1
        i += 1
    block_body = main_tf_text[match.end():i - 1]

    attrs = {}
    # Simple `key = "literal"` or `key = var.something` lines. Nested blocks
    # like `tags { ... }` are intentionally skipped -- out of scope for this
    # narrow, exercise-specific parser.
    for line in block_body.splitlines():
        line = line.strip()
        kv = re.match(r'^(\w+)\s*=\s*"([^"]*)"\s*$', line)
        if kv:
            attrs[kv.group(1)] = ("literal", kv.group(2))
            continue
        var_ref = re.match(r'^(\w+)\s*=\s*var\.(\w+)\s*$', line)
        if var_ref:
            attrs[var_ref.group(1)] = ("var", var_ref.group(2))
    return attrs


def resolve_attrs(attrs, var_defaults):
    """Turn {key: ("literal", v) | ("var", name)} into {key: resolved_value_or_None}."""
    resolved = {}
    for key, (kind, value) in attrs.items():
        if kind == "literal":
            resolved[key] = value
        else:  # kind == "var"
            resolved[key] = var_defaults.get(value)  # None if no default declared
    return resolved


def main():
    main_tf_path = sys.argv[1] if len(sys.argv) > 1 else "main.tf"
    variables_tf_path = sys.argv[2] if len(sys.argv) > 2 else "variables.tf"
    state_json_path = sys.argv[3] if len(sys.argv) > 3 else "state.json"

    main_tf_text = read_file(main_tf_path)
    variables_tf_text = read_file(variables_tf_path)

    var_defaults = parse_variable_defaults(variables_tf_text)
    raw_attrs = parse_resource_block(main_tf_text, "aws_instance", "gpu_trainer")
    resolved = resolve_attrs(raw_attrs, var_defaults)

    print("== Structural validation (no real terraform binary available) ==")
    missing = [arg for arg in REQUIRED_ARGS if arg not in raw_attrs]
    if missing:
        print(f"ERROR: aws_instance.gpu_trainer is missing required argument(s): {', '.join(missing)}")
        print("Fix main.tf (and variables.tf, if the argument should come from a variable) before continuing.")
        sys.exit(1)
    else:
        print("OK: all required arguments (ami, instance_type) are present.")

    unresolved = [k for k, v in resolved.items() if v is None]
    if unresolved:
        print(f"NOTE: {', '.join(unresolved)} reference a variable with no default -- "
              f"a value must be supplied via -var or a .tfvars file. Treating as 'unknown' for this diff.")

    print()
    print("== Simulated plan diff (main.tf vs. state.json) ==")

    with open(state_json_path, "r", encoding="utf-8") as f:
        state = json.load(f)
    state_attrs = state["resources"]["aws_instance.gpu_trainer"]["attributes"]

    to_add = 0
    to_change = 0
    to_replace = 0
    unchanged = 0

    for key, desired_value in sorted(resolved.items()):
        current_value = state_attrs.get(key)
        if desired_value is None:
            print(f"  ? {key} = (unknown -- no default and no value supplied)")
            continue
        if current_value is None:
            print(f"  + {key} = \"{desired_value}\" (new)")
            to_add += 1
        elif str(current_value) != str(desired_value):
            if key in FORCES_REPLACEMENT:
                print(f"  -/+ {key} = \"{current_value}\" -> \"{desired_value}\" # forces replacement")
                to_replace += 1
            else:
                print(f"  ~ {key} = \"{current_value}\" -> \"{desired_value}\"")
                to_change += 1
        else:
            print(f"    {key} = \"{desired_value}\" (no change)")
            unchanged += 1

    print()
    if to_replace:
        print(f"Plan: 1 to add/replace (forces destroy + recreate), {to_change} to change in place, "
              f"{unchanged} unchanged.")
    elif to_add and unchanged == 0 and to_change == 0:
        print(f"Plan: {to_add} attribute(s) new (first apply for this resource).")
    else:
        print(f"Plan: {to_add} to add, {to_change} to change, {unchanged} unchanged.")


if __name__ == "__main__":
    main()
