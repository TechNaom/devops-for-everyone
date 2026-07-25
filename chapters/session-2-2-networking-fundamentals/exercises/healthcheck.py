#!/usr/bin/env python3
"""
healthcheck.py -- a small TCP connectivity / health-check tool. (STARTER)

Session 2.2: Networking Fundamentals -- DevOps for Everyone, Week 2.

Standard library only -- no external dependencies allowed. This mirrors
the first real diagnostic step in the debugging chain from Part 4 of the
lesson: "can I even get a TCP connection to this thing?" -- the same
question a load balancer's own health check answers continuously.

Fill in the four TODOs below. Everything else (CLI parsing, the target
file loader, the report printer) is done for you so you can focus on the
actual networking logic.

Usage once complete:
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

    TODO 1: Implement this.
      - Strip whitespace from `raw`.
      - Raise ValueError("...") with a clear message if:
          * the string is empty
          * there's no ':' separating host and port
          * the host part is empty
          * the port isn't a valid integer
          * the port is out of the 1-65535 range
      - Otherwise return (host, port) as (str, int).

    Hint: str.rpartition(":") splits on the LAST colon, which matters if
    you ever extend this to support IPv6 addresses (which contain colons
    themselves) -- not required here, but good habit.
    """
    raise NotImplementedError("TODO 1: implement parse_target")


def check_tcp(host: str, port: int, timeout: float, retries: int) -> CheckResult:
    """Attempt a raw TCP connection to host:port and report the result.

    TODO 2: Implement the connection attempt.
      - Use `socket.create_connection((host, port), timeout=timeout)` as a
        context manager (`with ... :`) so the socket always gets closed.
      - Time the attempt with `time.monotonic()` before and after, and
        report latency in milliseconds, rounded to 2 decimal places.
      - A successful connect means the TCP three-way handshake completed
        -- that's your UP signal. No handshake completing (an exception)
        is your DOWN signal.

    TODO 3: Handle these exceptions distinctly:
      - socket.gaierror  -> the hostname itself failed to resolve (DNS
        problem, not a connectivity problem). Don't bother retrying --
        if the name doesn't resolve once, retrying immediately won't
        usually help.
      - socket.timeout, ConnectionRefusedError, OSError -> a real
        connection-level failure. These SHOULD be retried (up to
        `retries` attempts total) with a short sleep between attempts,
        the same "don't flap on one bad probe" idea a real load
        balancer's health-check threshold uses.

    TODO 4: On final failure (after retries are exhausted, or after a
    DNS failure), return a CheckResult with up=False, latency_ms=None,
    and a human-readable `error` string describing what went wrong.
    """
    target = f"{host}:{port}"
    raise NotImplementedError("TODO 2-4: implement check_tcp")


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
