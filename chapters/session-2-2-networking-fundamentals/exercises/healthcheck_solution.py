#!/usr/bin/env python3
"""
healthcheck.py -- a small TCP connectivity / health-check tool.

Reference solution for Session 2.2: Networking Fundamentals
(DevOps for Everyone, Week 2).

Standard library only -- no external dependencies. Mirrors the first
real diagnostic step in the debugging chain from Part 4 of the lesson:
"can I even get a TCP connection to this thing?"

Usage:
    python healthcheck.py host1:port1 host2:port2 ...
    python healthcheck.py --file targets.txt
    python healthcheck.py --file targets.txt --timeout 2 --retries 2
"""

import argparse
import socket
import sys
import time
from dataclasses import dataclass


@dataclass
class CheckResult:
    target: str
    host: str
    port: int
    up: bool
    latency_ms: float | None
    error: str | None
    attempts: int


def parse_target(raw: str) -> tuple[str, int]:
    """Parse a 'host:port' string into (host, port).

    Raises ValueError with a clear message on malformed input, since this
    is a diagnostic tool -- a confusing crash on bad input defeats the
    point of a tool meant to make debugging easier, not harder.
    """
    raw = raw.strip()
    if not raw:
        raise ValueError("empty target")
    if ":" not in raw:
        raise ValueError(f"target {raw!r} must be in host:port form")
    host, _, port_str = raw.rpartition(":")
    if not host:
        raise ValueError(f"target {raw!r} is missing a host")
    try:
        port = int(port_str)
    except ValueError:
        raise ValueError(f"target {raw!r} has a non-numeric port {port_str!r}")
    if not (0 < port < 65536):
        raise ValueError(f"target {raw!r} has an out-of-range port {port}")
    return host, port


def check_tcp(host: str, port: int, timeout: float, retries: int) -> CheckResult:
    """Attempt a raw TCP connection to host:port.

    A successful connect (the TCP three-way handshake completing) is the
    same unambiguous connect/fail signal a real load balancer health check
    relies on (Part 3 of the lesson) -- there's no partial-success state
    for a TCP connect attempt, which is exactly what makes it a good,
    fast diagnostic primitive.

    Retries with a short backoff avoid a single transient blip reporting
    a target as fully down, the same "don't flap on one bad probe" idea
    a real load balancer's health-check threshold uses.
    """
    target = f"{host}:{port}"
    last_error: str | None = None

    for attempt in range(1, retries + 1):
        start = time.monotonic()
        try:
            with socket.create_connection((host, port), timeout=timeout):
                elapsed_ms = (time.monotonic() - start) * 1000
                return CheckResult(
                    target=target, host=host, port=port,
                    up=True, latency_ms=round(elapsed_ms, 2),
                    error=None, attempts=attempt,
                )
        except socket.gaierror as exc:
            # DNS resolution failure -- the name itself didn't resolve.
            last_error = f"DNS resolution failed: {exc}"
            break  # retrying won't help if the name doesn't resolve
        except (socket.timeout, ConnectionRefusedError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(0.2)
            continue

    return CheckResult(
        target=target, host=host, port=port,
        up=False, latency_ms=None, error=last_error, attempts=retries,
    )


def load_targets_from_file(path: str) -> list[str]:
    targets = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            targets.append(line)
    return targets


def print_report(results: list[CheckResult]) -> None:
    name_width = max((len(r.target) for r in results), default=10)
    name_width = max(name_width, len("TARGET"))

    header = f"{'TARGET':<{name_width}}  {'STATUS':<6}  {'LATENCY':>9}  DETAIL"
    print(header)
    print("-" * len(header))

    for r in results:
        status = "UP" if r.up else "DOWN"
        latency = f"{r.latency_ms} ms" if r.latency_ms is not None else "--"
        detail = r.error if r.error else f"connected on attempt {r.attempts}"
        print(f"{r.target:<{name_width}}  {status:<6}  {latency:>9}  {detail}")

    up_count = sum(1 for r in results if r.up)
    print()
    print(f"{up_count}/{len(results)} targets reachable")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check TCP connectivity to a list of host:port targets."
    )
    parser.add_argument(
        "targets", nargs="*",
        help="targets in host:port form, e.g. example.com:443",
    )
    parser.add_argument(
        "--file", "-f",
        help="path to a file with one host:port target per line "
             "(blank lines and lines starting with # are ignored)",
    )
    parser.add_argument(
        "--timeout", type=float, default=3.0,
        help="connection timeout in seconds per attempt (default: 3.0)",
    )
    parser.add_argument(
        "--retries", type=int, default=1,
        help="number of connection attempts before reporting DOWN (default: 1)",
    )
    args = parser.parse_args(argv)

    raw_targets = list(args.targets)
    if args.file:
        raw_targets.extend(load_targets_from_file(args.file))

    if not raw_targets:
        parser.error("no targets given -- pass host:port arguments or --file")

    results: list[CheckResult] = []
    exit_code = 0
    for raw in raw_targets:
        try:
            host, port = parse_target(raw)
        except ValueError as exc:
            print(f"skipping invalid target: {exc}", file=sys.stderr)
            exit_code = 2
            continue
        result = check_tcp(host, port, timeout=args.timeout, retries=args.retries)
        results.append(result)
        if not result.up:
            exit_code = max(exit_code, 1)

    print_report(results)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
