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


def check_base_image_pinned(instructions) -> CheckResult:
    from_lines = [rest for instr, rest in instructions if instr == "FROM"]
    unpinned = []
    for rest in from_lines:
        image_ref = rest.split()[0]  # drop a trailing "AS stage_name"
        image = image_ref.split("@")[0]  # ignore digest pins for this check
        if ":" not in image:
            unpinned.append(image_ref + " (no tag -> resolves to :latest)")
        elif image.rsplit(":", 1)[1] == "latest":
            unpinned.append(image_ref)
    if unpinned:
        return CheckResult(
            "Base image pinned to a specific version",
            False,
            f"unpinned/`latest` base image(s): {', '.join(unpinned)}",
        )
    return CheckResult(
        "Base image pinned to a specific version", True, f"{len(from_lines)} FROM line(s), all pinned"
    )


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


def check_no_hardcoded_secrets(instructions) -> CheckResult:
    offenders = []
    for instr, rest in instructions:
        if instr not in ("ENV", "ARG"):
            continue
        for token in re.split(r"\s+", rest):
            if "=" not in token:
                continue
            key, _, value = token.partition("=")
            value = value.strip('"\'')
            if SECRET_KEY_PATTERN.search(key) and value and not PLACEHOLDER_PATTERN.match(value):
                offenders.append(f"{instr} {key}=...")
    if offenders:
        return CheckResult(
            "No hardcoded secret-shaped values", False, f"suspicious assignment(s): {', '.join(offenders)}"
        )
    return CheckResult("No hardcoded secret-shaped values", True, "no secret-shaped ENV/ARG values found")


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
