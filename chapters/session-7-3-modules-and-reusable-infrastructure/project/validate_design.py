#!/usr/bin/env python3
"""
Design Validator: gpu-node-pool Module Interface
==================================================

Session 7.3 Pro-path project.

The Core-path exercise gave you a module schema and checked call sites
against it. This project flips the direction: YOU design the
`gpu-node-pool` module's full variable interface from scratch --
types, required-vs-optional status, sane defaults, and validation rules
for every variable -- then write 2-3 example call sites for different
teams and a justification for every variable-vs-hardcoded-convention
choice you made (Part 2 and Part 4 of the lesson, applied for real).

This script is the tool that checks YOUR OWN design for internal
consistency, in two passes:

  PASS 1 -- lint_interface(): does your interface JSON itself make sense?
    - every variable has a name, a type in {string, number, bool, list},
      and a non-empty description
    - a variable can't be BOTH required AND carry a default (required
      means "no sane default exists"; if it has a default, it's not
      required)
    - a variable that ISN'T required MUST carry a default (an optional
      variable with no default is just a missing required variable in
      disguise)
    - an enum-like variable (one whose description mentions a fixed set
      of allowed values, e.g. gpu_type or priority_class) should declare
      a "validation": {"allowed_values": [...]} block -- Part 2's
      validation-rules-catch-mistakes-at-plan-time argument, checked
      structurally

  PASS 2 -- check_call_sites(): do YOUR OWN example call sites actually
    satisfy the interface you just designed? (Reuses the same
    missing-required / unknown-var / type-mismatch / validation-violation
    logic the Core-path exercise built, now pointed at your own files.)

Complete the four TODOs, then run:

    python -m py_compile validate_design.py
    python validate_design.py gpu_node_pool_interface.json call_sites.json

A correct design with correct call sites should print zero lint issues
and "N/N call sites valid".
"""

import json
import sys


TYPE_MAP = {
    "string": str,
    "number": (int, float),
    "bool": bool,
    "list": list,
}


def _type_matches(value, declared_type):
    expected = TYPE_MAP[declared_type]
    if declared_type == "number":
        return isinstance(value, expected) and not isinstance(value, bool)
    if declared_type == "bool":
        return isinstance(value, bool)
    return isinstance(value, expected)


def load_interface(path):
    """
    TODO 1: Load the interface JSON file you authored at `path`. It has
    a top-level "variables" key holding a LIST of variable spec dicts,
    each with at least "name", "type", "required", "description", and
    optionally "default" and "validation". Return that list AS-IS (do
    not re-key it here -- lint_interface needs to walk the raw list to
    catch duplicate names, which a dict keyed by name would silently hide).
    """
    raise NotImplementedError("TODO 1: implement load_interface")


def lint_interface(variables):
    """
    TODO 2: Given the raw list of variable spec dicts from load_interface,
    return a list of human-readable issue strings (empty list = clean).
    Check, for EVERY variable:
      - "name", "type", "required", "description" keys are all present
      - "type" is one of TYPE_MAP's keys
      - "description" is a non-empty string
      - if required is True: "default" must NOT be present
      - if required is False: "default" MUST be present
      - if the variable's name is "gpu_type" or "priority_class" (the
        two enum-like variables this module's interface needs): a
        "validation" key must be present with an "allowed_values" list
        inside it.
    Also check ACROSS the whole list:
      - no two variables share the same "name" (duplicate variable names)
    Each violation should become one descriptive string in the returned
    list, e.g. "gpu_type: enum-like variable missing 'validation.allowed_values'".
    """
    raise NotImplementedError("TODO 2: implement lint_interface")


def check_call_sites(variables, call_sites):
    """
    TODO 3: Given the (already-linted) list of variable specs and a list
    of call sites (each with "name" and "inputs"), return a list of
    per-call-site result dicts, one per call site:

        {
          "name": call_site["name"],
          "missing_required": [...],
          "unknown_vars": [...],
          "type_mismatches": [...],
          "validation_violations": [...],   # NEW vs. the exercise:
                                             # for any input whose variable
                                             # declares "validation":
                                             # {"allowed_values": [...]},
                                             # flag it if the supplied value
                                             # isn't IN that allowed list.
          "valid": bool,   # True only if ALL FOUR lists above are empty
        }

    Build a dict keyed by variable name from `variables` first (you'll
    need name -> spec lookups repeatedly). The missing_required /
    unknown_vars / type_mismatches logic is exactly what the Core-path
    exercise's check_call_site() does -- validation_violations is the one
    new check this project's schema format adds on top of that.
    """
    raise NotImplementedError("TODO 3: implement check_call_sites")


def run(interface_path, call_sites_path):
    """
    TODO 4: Tie it together.
      1. Load the interface (load_interface) and call sites (plain
         json.load is fine for call sites -- same format as the exercise).
      2. Run lint_interface() on the loaded variables and print every
         issue found, or a clean message if there are none.
      3. Run check_call_sites() and print a report block per call site
         (same shape as the exercise's report), plus a final summary line
         "N/M call sites valid".
      4. Return (lint_issues, call_site_results) for anything that wants
         to check this programmatically.
    """
    raise NotImplementedError("TODO 4: implement run")


def main():
    if len(sys.argv) != 3:
        print("Usage: python validate_design.py <gpu_node_pool_interface.json> <call_sites.json>")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
