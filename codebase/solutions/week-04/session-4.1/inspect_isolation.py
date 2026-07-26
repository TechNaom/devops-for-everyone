#!/usr/bin/env python3
"""
inspect_isolation.py

A tiny, stdlib-only "trivial app" that reports on the current process's
identity and, where the kernel exposes it, some isolation-relevant facts
about the world it thinks it's running in.

Run this exact, unmodified script two ways and compare the output:

    1. Directly on your host:      python inspect_isolation.py
    2. Inside a container:         docker build -t isolation-demo .
                                    docker run --rm isolation-demo

The code itself never branches on "am I in a container" -- it just asks
the operating system the same honest questions both times. Any difference
you see in the output is namespaces and cgroups doing their job, not a
special code path.

Nothing here requires any third-party package -- only the standard library,
so it runs identically on a bare Python install or inside the slim base
image used by the accompanying Dockerfile.
"""

from __future__ import annotations

import os
import platform
import socket
import sys


def section(title: str) -> None:
    print(f"\n--- {title} ---")


def read_file_safely(path: str) -> str | None:
    """Return a file's contents, or None if it can't be read for any reason."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def report_basic_identity() -> None:
    section("Process identity")
    print(f"PID (this process):        {os.getpid()}")
    print(f"PPID (parent process):     {os.getppid()}")
    print(f"Hostname:                  {socket.gethostname()}")
    print(f"Platform:                  {platform.system()} {platform.release()}")
    print(f"Python:                    {sys.version.split()[0]}")


def report_linux_proc_details() -> None:
    section("/proc/self inspection (Linux only)")

    status = read_file_safely("/proc/self/status")
    if status is None:
        print("Could not read /proc/self/status.")
    else:
        wanted_fields = ("Pid", "PPid", "NSpid", "Uid", "Gid", "Threads")
        for line in status.splitlines():
            key = line.split(":", 1)[0].strip()
            if key in wanted_fields:
                print(f"{key + ':':<12} {line.split(':', 1)[1].strip()}")
        print(
            "  (NSpid, when present, lists the PID as seen from each nested\n"
            "   PID namespace, outermost first -- inside a container, the last\n"
            "   number is almost always 1, since the container's main process\n"
            "   is PID 1 *inside its own namespace* even though the host sees\n"
            "   a completely different, real PID for that same process.)"
        )

    cgroup = read_file_safely("/proc/self/cgroup")
    if cgroup is None:
        print("Could not read /proc/self/cgroup.")
    else:
        print("\ncgroup membership for this process:")
        for line in cgroup.strip().splitlines():
            print(f"  {line}")
        looks_containerized = any(
            token in cgroup for token in ("docker", "kubepods", "containerd")
        )
        print(
            f"\n  cgroup path mentions a container runtime: "
            f"{'yes' if looks_containerized else 'no'}"
        )

    dockerenv_present = os.path.exists("/.dockerenv")
    print(f"\n/.dockerenv present: {dockerenv_present} "
          f"(a common, informal signal that this process is inside a "
          f"Docker container -- not a kernel guarantee, just a file Docker "
          f"happens to leave behind)")

    try:
        mounts = read_file_safely("/proc/self/mounts")
        mount_count = len(mounts.strip().splitlines()) if mounts else 0
        print(f"\nMounts visible to this process: {mount_count}")
        print(
            "  (Run this on your host vs. inside the container and compare "
            "the count --\n   the container's mount namespace almost always "
            "sees far fewer mounts than\n   a real host does, because it has "
            "its own private view of the filesystem tree.)"
        )
    except Exception:
        print("\nCould not enumerate /proc/self/mounts.")


def main() -> None:
    print("=" * 60)
    print("Isolation inspection report")
    print("=" * 60)

    report_basic_identity()

    if platform.system() == "Linux":
        report_linux_proc_details()
    else:
        section("/proc/self inspection")
        print(
            f"Skipped: /proc is a Linux-specific interface, and this process "
            f"is running on {platform.system()}, not Linux. This is exactly "
            f"why the exercise's Dockerfile uses a Linux base image -- run "
            f"this same script inside that container to see the Linux-only "
            f"section populate, even if your host OS is Windows or macOS."
        )

    print("\nDone.")


if __name__ == "__main__":
    main()
