#!/usr/bin/env python3
"""
Module Interface Contract Checker
==================================

Session 7.3 -- Modules & Reusable Infrastructure.

A real module system (and `terraform plan` itself, in part) checks every
call site against a module's declared variable interface *before* anything
is provisioned: does this call site supply every required variable, and
does it only pass variables the module actually declares? This script
implements exactly that check, offline, against two JSON files:

  - a module SCHEMA (the module's declared `variable` blocks: name, type,
    required, and -- for optional variables -- a default), and
  - a list of CALL SITES (each one a set of inputs a caller passed in,
    the JSON equivalent of a `module "..." { ... }` block).

For every call site, this script must report:
  1. missing_required -- required variables the module declares that this
     call site did NOT supply (and that have no default to fall back on).
  2. unknown_vars      -- keys this call site passed that the module does
     NOT declare as a variable at all (a typo, or a stale/removed variable).
  3. type_mismatches   -- keys the call site DID declare correctly (present
     in the schema) but supplied a value of the wrong type (e.g. passing
     the string "4" where the module declares `gpu_count` as `number`).

A call site is "valid" only if all three lists are empty.

Complete the four TODOs below, then run:

    python -m py_compile contract_checker.py
    python contract_checker.py module_schema.json call_sites.json

Expected output: one report block per call site (its name, whether it's
valid, and any missing/unknown/mismatched variables), followed by a
summary line with counts of valid vs. invalid call sites.
"""

import json
import sys


# Maps a schema's declared "type" string to the Python type(s) a supplied
# JSON value must match. NOTE: in Python, bool is a subclass of int, so a
# JSON `true`/`false` would otherwise slip past a naive `isinstance(x, int)`
# check for "number" -- the reference solution below the TODOs guards
# against that explicitly; keep that in mind if you touch this map.
TYPE_MAP = {
    "string": str,
    "number": (int, float),
    "bool": bool,
    "list": list,
}


def load_schema(path):
    """
    TODO 1: Load the module schema JSON file at `path` and return a dict
    mapping variable name -> its full spec dict, e.g.:

        {
          "team_name": {"name": "team_name", "type": "string",
                         "required": true, "description": "..."},
          "priority_class": {"name": "priority_class", "type": "string",
                              "required": false, "default": "standard", ...},
          ...
        }

    The raw JSON file has a top-level "variables" key holding a LIST of
    variable spec dicts -- your job is to re-key that list into a dict
    by each variable's "name", so lookups by name are O(1) later.
    """
    raise NotImplementedError("TODO 1: implement load_schema")


def load_call_sites(path):
    """
    TODO 2: Load the call sites JSON file at `path` and return the parsed
    list of call site dicts as-is (each one has a "name" and an "inputs"
    dict). No re-keying needed here -- just parse and return the list.
    """
    raise NotImplementedError("TODO 2: implement load_call_sites")


def check_call_site(call_site, schema):
    """
    TODO 3: Check a single call site's "inputs" against `schema` (the dict
    produced by load_schema) and return a dict:

        {
          "name": call_site["name"],
          "missing_required": [...],   # required variable names not supplied
          "unknown_vars": [...],       # input keys schema doesn't declare
          "type_mismatches": [...],    # list of "var_name (expected TYPE, got got_type)"
          "valid": bool,               # True only if all three lists above are empty
        }

    Rules, precisely:
      - missing_required: a variable is missing if schema[name]["required"]
        is True AND that name is not a key in call_site["inputs"] at all.
        (A variable with a default is, by definition, never "required" in
        this schema format -- required and default are mutually exclusive
        in how this schema is authored.)
      - unknown_vars: any key in call_site["inputs"] that is NOT a key in
        `schema` at all.
      - type_mismatches: for every key in call_site["inputs"] that IS a
        known schema variable, check whether the supplied value's Python
        type matches TYPE_MAP[schema[key]["type"]] via isinstance(). Skip
        type-checking entirely for unknown vars (those are already
        reported via unknown_vars, not type_mismatches). Format each
        mismatch as an entry in "type_mismatches", e.g.:
        "gpu_count (expected number, got str)".
        Watch the bool/int trap noted above the TYPE_MAP.
    """
    raise NotImplementedError("TODO 3: implement check_call_site")


def run_checks(schema_path, call_sites_path):
    """
    TODO 4: Tie it together.
      1. Load the schema and the call sites.
      2. Run check_call_site() over every call site.
      3. Print a report block per call site: its name, VALID or INVALID,
         and any missing_required / unknown_vars / type_mismatches (only
         print each section if it's non-empty).
      4. Print a final summary line: "N/M call sites valid" (N = count of
         valid call sites, M = total call sites).
      5. Return the list of per-call-site result dicts (useful for tests).
    """
    raise NotImplementedError("TODO 4: implement run_checks")


def main():
    if len(sys.argv) != 3:
        print("Usage: python contract_checker.py <module_schema.json> <call_sites.json>")
        sys.exit(1)
    run_checks(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
