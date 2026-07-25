#!/usr/bin/env python3
"""
check_gpu_readiness.py -- Session 2.6 exercise scaffold

Checks whether this host is ready to run a GPU workload:

  1. Does `nvidia-smi` exist and run successfully?
  2. Is there enough free disk space for model artifacts?

Designed to be called two ways:
  - Directly, by a human or CI job: `python3 check_gpu_readiness.py`
  - As a sub-check from check_host_readiness.sh, which is why every
    result is also reported as a clean process exit code (0 = all
    passed, 1 = at least one check failed) in addition to printed text.

--simulate mode exists so this script (and anything that calls it) is
testable on a laptop with no GPU at all -- the same pattern used in
Session 2.5's exercise. In simulate mode we never touch the real
`nvidia-smi` binary; we fabricate a plausible successful response.
"""

import argparse
import shutil
import subprocess
import sys


def check_nvidia_smi(simulate: bool):
    """Return (passed: bool, message: str)."""
    if simulate:
        # Pretend nvidia-smi ran and reported one healthy GPU.
        return True, "nvidia-smi found and responding (simulated: 1x GPU, driver 535.104.05)"

    nvidia_smi_path = shutil.which("nvidia-smi")
    if not nvidia_smi_path:
        return False, "nvidia-smi not found on PATH -- no NVIDIA driver appears to be installed"

    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:
        return False, f"nvidia-smi exists but failed to run: {exc}"

    if result.returncode != 0:
        return False, f"nvidia-smi exited with code {result.returncode}: {result.stderr.strip()}"

    output = result.stdout.strip()
    if not output:
        return False, "nvidia-smi ran but reported no GPUs"

    return True, f"nvidia-smi found and responding ({output.splitlines()[0]})"


def check_disk_space(path: str, min_gb: float, simulate: bool):
    """Return (passed: bool, message: str)."""
    if simulate:
        free_gb = 512.0
    else:
        usage = shutil.disk_usage(path)
        free_gb = usage.free / (1024 ** 3)

    passed = free_gb >= min_gb
    note = " (simulated)" if simulate else ""
    return passed, f"{free_gb:.1f} GB free at {path}, need {min_gb:.1f} GB{note}"


def main():
    parser = argparse.ArgumentParser(description="Check GPU-workload readiness of this host.")
    parser.add_argument("--simulate", action="store_true",
                         help="Fabricate a healthy GPU + disk result instead of touching real hardware.")
    parser.add_argument("--path", default=".",
                         help="Directory to check for model-artifact disk space (default: current dir).")
    parser.add_argument("--min-disk-gb", type=float, default=20.0,
                         help="Minimum free disk space required, in GB (default: 20).")
    args = parser.parse_args()

    checks = []
    checks.append(("nvidia-smi present and responding", *check_nvidia_smi(args.simulate)))
    checks.append(("sufficient disk space for model artifacts",
                    *check_disk_space(args.path, args.min_disk_gb, args.simulate)))

    for name, passed, message in checks:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}: {message}")

    if all(passed for _, passed, _ in checks):
        print("GPU readiness: all checks passed")
        sys.exit(0)
    else:
        print("GPU readiness: at least one check failed")
        sys.exit(1)


if __name__ == "__main__":
    main()
