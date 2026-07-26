#!/usr/bin/env python3
"""
dockerfile_checklist.py -- a lightweight, stand-in "security scan."

This is NOT a real vulnerability scanner (that's Trivy/Grype/Snyk --
Session 4.3). It's a fast, dependency-free, offline sanity check that
reads a Dockerfile as plain text and flags the specific red flags
Session 4.3 named as the ones that actually bite teams in production:

  1. Base image pinned to a specific version tag (not `latest`, not
     an untagged image, which silently resolves to `latest` anyway).
  2. The image drops root before running -- a `USER` instruction sets
     a non-root, non-zero user for the final stage.
  3. It's an actual multi-stage build -- a build stage's tools and
     caches never ship in what runs in production.
  4. No secret-shaped values hardcoded into ENV/ARG instructions.
  5. A sibling .dockerignore exists, so build context (and the image
     layer that copies it) doesn't accidentally include .git, local
     venvs, or other junk that bloats the image or leaks history.

Usage:
    python dockerfile_checklist.py <path-to-Dockerfile>

Exit code 0 if every check passes, 1 if any REQUIRED check fails.

--------------------------------------------------------------------
TWO of the checks below are left for YOU to implement (see the TODO
blocks). Everything else -- parsing, the other checks, the CLI, the
report printer -- is done for you. Until both TODOs are filled in,
running this script will crash with NotImplementedError -- that's
expected, and it's how you'll know there's still work to do.
--------------------------------------------------------------------
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass

SECRET_KEY_PATTERN = re.compile(
    r"\b(API_KEY|SECRET|PASSWORD|PASSWD|TOKEN|ACCESS_KEY)\b", re.IGNORECASE
)
# A value that "looks like" a real credential rather than a placeholder
# or a reference to a build-time variable.
PLACEHOLDER_PATTERN = re.compile(r"^\$|^\{.*\}$|^<.*>$|^changeme$", re.IGNORECASE)


@dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str
    required: bool = True


def _strip_comment(line: str) -> str:
    return line.split("#", 1)[0].rstrip()


def parse_instructions(text: str):
    """Return a list of (INSTRUCTION, rest_of_line) tuples, comments stripped."""
    instructions = []
    for raw in text.splitlines():
        line = _strip_comment(raw).strip()
        if not line:
            continue
        parts = line.split(None, 1)
        instr = parts[0].upper()
        rest = parts[1] if len(parts) > 1 else ""
        instructions.append((instr, rest))
    return instructions


# ---------------------------------------------------------------------------
# TODO 1: check_base_image_pinned
#
# `instructions` is a list of (INSTRUCTION, rest_of_line) tuples, already
# parsed and comment-stripped for you (see parse_instructions above).
#
# Collect the `rest` of every `FROM` instruction. For each one, the image
# reference is the first whitespace-separated token (watch out for a
# trailing `AS stage_name`, e.g. "python:3.11.9-slim AS builder" -- you
# only want the "python:3.11.9-slim" part). An image reference is
# considered UNPINNED if:
#   - it has no ":" at all (no tag -> Docker silently resolves to :latest), OR
#   - its tag (the part after the LAST ":", ignoring an "@digest" suffix)
#     is literally "latest".
#
# Return a CheckResult named "Base image pinned to a specific version":
#   - passed=False, listing every unpinned/`latest` image reference found,
#     if there's at least one problem image.
#   - passed=True, noting how many FROM lines were found and that all are
#     pinned, otherwise.
#
# Hint: look at check_multi_stage below for the pattern of pulling every
# FROM line's `rest` out of `instructions`.
# ---------------------------------------------------------------------------
def check_base_image_pinned(instructions) -> CheckResult:
    raise NotImplementedError("TODO 1: implement check_base_image_pinned")


def check_multi_stage(instructions) -> CheckResult:
    from_lines = [rest for instr, rest in instructions if instr == "FROM"]
    named_stages = [rest for rest in from_lines if re.search(r"\bAS\b", rest, re.IGNORECASE)]
    if len(from_lines) >= 2 and named_stages:
        return CheckResult(
            "Multi-stage build", True, f"{len(from_lines)} stages, {len(named_stages)} named"
        )
    return CheckResult(
        "Multi-stage build",
        False,
        f"only {len(from_lines)} FROM instruction(s) -- build tools/caches likely ship to runtime",
    )


def check_non_root_user(instructions) -> CheckResult:
    user_values = [rest.strip() for instr, rest in instructions if instr == "USER"]
    if not user_values:
        return CheckResult("Runs as a non-root USER", False, "no USER instruction -- defaults to root")
    last_user = user_values[-1]
    if last_user in ("root", "0", "0:0"):
        return CheckResult("Runs as a non-root USER", False, f"final USER is `{last_user}`")
    return CheckResult("Runs as a non-root USER", True, f"final USER is `{last_user}`")


# ---------------------------------------------------------------------------
# TODO 2: check_no_hardcoded_secrets
#
# Walk `instructions`, and for every ENV or ARG instruction, split its
# `rest` on whitespace into individual "KEY=value" tokens (a single ENV
# or ARG line can set more than one variable). For each token that
# contains "=", split it into `key` and `value` on the FIRST "=".
#
# A token is suspicious if ALL of the following hold:
#   - SECRET_KEY_PATTERN.search(key) matches (the key looks secret-shaped,
#     e.g. API_KEY, PASSWORD, TOKEN -- the pattern is already defined above)
#   - `value` (after stripping surrounding quote characters -- see
#     str.strip('"\'')) is non-empty
#   - PLACEHOLDER_PATTERN.match(value) does NOT match (i.e. the value
#     doesn't look like an obvious placeholder such as "$SOME_VAR",
#     "{{ secret }}", "<changeme>", or the literal word "changeme")
#
# Collect a list of offenders as strings like "ENV API_KEY=..." (the
# instruction name plus the suspicious key, not the actual value -- don't
# echo the secret itself back in the report).
#
# Return a CheckResult named "No hardcoded secret-shaped values":
#   - passed=False, joining the offenders in the detail message, if any
#     were found.
#   - passed=True, noting that no secret-shaped ENV/ARG values were found,
#     otherwise.
# ---------------------------------------------------------------------------
def check_no_hardcoded_secrets(instructions) -> CheckResult:
    raise NotImplementedError("TODO 2: implement check_no_hardcoded_secrets")


def check_dockerignore_present(dockerfile_path: str) -> CheckResult:
    sibling = os.path.join(os.path.dirname(os.path.abspath(dockerfile_path)) or ".", ".dockerignore")
    if os.path.isfile(sibling):
        return CheckResult(".dockerignore present", True, sibling)
    return CheckResult(".dockerignore present", False, f"no .dockerignore next to {dockerfile_path}")


def check_healthcheck_present(instructions) -> CheckResult:
    has_healthcheck = any(instr == "HEALTHCHECK" for instr, _ in instructions)
    return CheckResult(
        "HEALTHCHECK defined (recommended, not required)",
        has_healthcheck,
        "present" if has_healthcheck else "missing -- orchestrators can't tell 'running' from 'ready'",
        required=False,
    )


CHECKS = [
    check_base_image_pinned,
    check_multi_stage,
    check_non_root_user,
    check_no_hardcoded_secrets,
]


def run_checklist(dockerfile_path: str) -> list[CheckResult]:
    with open(dockerfile_path, encoding="utf-8") as f:
        text = f.read()
    instructions = parse_instructions(text)

    results = [check(instructions) for check in CHECKS]
    results.append(check_dockerignore_present(dockerfile_path))
    results.append(check_healthcheck_present(instructions))
    return results


def main(argv):
    if len(argv) != 2:
        print(f"usage: python {os.path.basename(argv[0])} <path-to-Dockerfile>")
        return 2

    dockerfile_path = argv[1]
    results = run_checklist(dockerfile_path)

    print(f"Dockerfile checklist: {dockerfile_path}\n")
    required_failed = False
    for r in results:
        tag = "REQUIRED" if r.required else "advisory"
        status = "PASS" if r.passed else "FAIL"
        print(f"  [{status}] ({tag}) {r.name}\n           {r.detail}")
        if r.required and not r.passed:
            required_failed = True

    print()
    if required_failed:
        print("RESULT: FAIL -- one or more required checks failed. Fix before pushing to a registry.")
        return 1
    print("RESULT: PASS -- all required checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
