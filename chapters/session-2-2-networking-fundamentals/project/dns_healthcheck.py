#!/usr/bin/env python3
"""
dns_healthcheck.py -- Pro-path project starter.

Session 2.2: Networking Fundamentals -- DevOps for Everyone, Week 2.

Extends the Core-path healthcheck.py exercise with a DNS resolution
step: for each target, resolve the hostname first (timing it
separately from the TCP connect), then attempt the TCP connect using
the already-resolved IP. Standard library only.

Start from your completed exercises/healthcheck.py logic for the TCP
connect piece (already ported in below) -- your job is the two DNS
TODOs.

Usage once complete:
    python dns_healthcheck.py host1:port1 host2:port2 ...
    python dns_healthcheck.py --file targets.txt --timeout 2 --retries 2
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
    resolved_ip: str | None
    dns_ok: bool
    dns_ms: float | None
    up: bool
    latency_ms: float | None
    error: str | None
    attempts: int


def parse_target(raw: str) -> tuple[str, int]:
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


def resolve_host(host: str) -> tuple[str | None, float, str | None]:
    """Resolve `host` to an IP address, timing the lookup.

    TODO 1: Call `socket.getaddrinfo(host, None, family=socket.AF_UNSPEC,
    type=socket.SOCK_STREAM)`, timed with `time.monotonic()` before and
    after. `getaddrinfo` is the modern, protocol-agnostic resolver call
    (works for IPv4 and IPv6, and is what socket.create_connection uses
    internally) -- prefer it over the legacy, IPv4-only
    `socket.gethostbyname`.

    `getaddrinfo` returns a list of tuples; the IP address you want is
    `infos[0][4][0]` for the first result.

    TODO 2: Catch `socket.gaierror` -- this is DNS resolution failing
    outright (the name doesn't resolve at all). On failure, return
    (None, elapsed_ms, "a clear error message"). On success, return
    (resolved_ip, elapsed_ms, None).

    Return type: (resolved_ip: str | None, elapsed_ms: float, error: str | None)
    """
    raise NotImplementedError("TODO 1-2: implement resolve_host")


def check_tcp(host: str, resolved_ip: str, port: int, timeout: float, retries: int) -> tuple[bool, float | None, str | None, int]:
    """Attempt a TCP connect to the already-resolved IP. (Provided for you --
    this is the same logic from the Core-path exercise, just connecting
    to `resolved_ip` instead of `host` so the DNS timing from
    resolve_host() isn't paid twice.)
    """
    last_error: str | None = None
    for attempt in range(1, retries + 1):
        start = time.monotonic()
        try:
            with socket.create_connection((resolved_ip, port), timeout=timeout):
                elapsed_ms = (time.monotonic() - start) * 1000
                return True, round(elapsed_ms, 2), None, attempt
        except (socket.timeout, ConnectionRefusedError, OSError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(0.2)
            continue
    return False, None, last_error, retries


def check_target(raw: str, timeout: float, retries: int) -> CheckResult:
    host, port = parse_target(raw)
    target = f"{host}:{port}"

    resolved_ip, dns_ms, dns_error = resolve_host(host)
    if resolved_ip is None:
        return CheckResult(
            target=target, host=host, port=port,
            resolved_ip=None, dns_ok=False, dns_ms=dns_ms,
            up=False, latency_ms=None, error=dns_error, attempts=0,
        )

    up, latency_ms, tcp_error, attempts = check_tcp(host, resolved_ip, port, timeout, retries)
    return CheckResult(
        target=target, host=host, port=port,
        resolved_ip=resolved_ip, dns_ok=True, dns_ms=dns_ms,
        up=up, latency_ms=latency_ms, error=tcp_error, attempts=attempts,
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

    header = (f"{'TARGET':<{name_width}}  {'DNS':<6}  {'DNS TIME':>9}  "
              f"{'RESOLVED IP':<15}  {'STATUS':<6}  {'CONNECT':>9}  DETAIL")
    print(header)
    print("-" * len(header))

    for r in results:
        dns_status = "OK" if r.dns_ok else "FAIL"
        dns_time = f"{r.dns_ms} ms" if r.dns_ms is not None else "--"
        ip_display = r.resolved_ip or "--"
        status = "UP" if r.up else "DOWN"
        latency = f"{r.latency_ms} ms" if r.latency_ms is not None else "--"
        detail = r.error if r.error else f"connected on attempt {r.attempts}"
        print(f"{r.target:<{name_width}}  {dns_status:<6}  {dns_time:>9}  "
              f"{ip_display:<15}  {status:<6}  {latency:>9}  {detail}")

    up_count = sum(1 for r in results if r.up)
    dns_ok_count = sum(1 for r in results if r.dns_ok)
    print()
    print(f"{dns_ok_count}/{len(results)} resolved via DNS, "
          f"{up_count}/{len(results)} reachable over TCP")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check DNS resolution + TCP connectivity for host:port targets."
    )
    parser.add_argument("targets", nargs="*", help="targets in host:port form")
    parser.add_argument("--file", "-f", help="path to a file with one host:port target per line")
    parser.add_argument("--timeout", type=float, default=3.0, help="per-attempt timeout in seconds")
    parser.add_argument("--retries", type=int, default=1, help="TCP connection attempts before DOWN")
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
            result = check_target(raw, timeout=args.timeout, retries=args.retries)
        except ValueError as exc:
            print(f"skipping invalid target: {exc}", file=sys.stderr)
            exit_code = 2
            continue
        results.append(result)
        if not result.up:
            exit_code = max(exit_code, 1)

    print_report(results)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
