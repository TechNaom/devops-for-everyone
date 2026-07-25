"""
Reference solution -- Session 2.5: GPU & CUDA Environment Basics

GPU Health Checker (Core-path exercise)

Parses `nvidia-smi`'s default text output and flags two conditions a real
GPU-ops team actually watches for:

  1. GPU memory usage above a configurable threshold (percent of total VRAM).
  2. A process holding GPU memory whose name isn't on an "expected process"
     allowlist -- a cheap first signal that something unexpected (a stray
     process, a forgotten job, something that doesn't belong on a training
     box at all) is sitting on the card.

Works two ways:
  --simulate           Parse built-in fixture text that looks exactly like
                        real `nvidia-smi` output -- no GPU or driver needed.
                        This is the mode every learner can run.
  (no --simulate)       Shell out to the real `nvidia-smi` binary via
                        subprocess and parse its actual output, if one is
                        installed on this machine.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py --simulate
Run: python solution.py --simulate --scenario rogue_process
Run: python solution.py --simulate --mem-threshold 70
"""

import argparse
import re
import subprocess
import sys

# --- Fixture data ------------------------------------------------------------
# Each fixture is byte-for-byte the shape of real `nvidia-smi` default output
# (no arguments) for a single-GPU host: a header banner with driver/CUDA
# version, a GPU stats table, and a process table. Three scenarios, so you can
# exercise both flag conditions without ever touching a real GPU.

SCENARIO_NORMAL = """\
Wed Jul 22 14:32:10 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 535.104.05             Driver Version: 535.104.05   CUDA Version: 12.2        |
|-----------------------------------------+----------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |         Memory-Usage | GPU-Util  Compute M. |
|                                         |                      |               MIG M. |
|===========================================+======================+======================|
|   0  NVIDIA A100-SXM4-40GB          On  | 00000000:00:1E.0 Off |                    0 |
| N/A   45C    P0             68W / 400W |   9200MiB / 40960MiB |     41%      Default |
|                                         |                      |             Disabled |
+-----------------------------------------+----------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                               |
|  GPU   GI   CI        PID   Type   Process name                            GPU Memory   |
|        ID   ID                                                             Usage        |
|===========================================================================================|
|    0   N/A  N/A     12345      C   python3                                    9200MiB   |
+-----------------------------------------------------------------------------------------+
"""

SCENARIO_HIGH_MEMORY = """\
Wed Jul 22 14:41:55 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 535.104.05             Driver Version: 535.104.05   CUDA Version: 12.2        |
|-----------------------------------------+----------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |         Memory-Usage | GPU-Util  Compute M. |
|                                         |                      |               MIG M. |
|===========================================+======================+======================|
|   0  NVIDIA A100-SXM4-40GB          On  | 00000000:00:1E.0 Off |                    0 |
| N/A   62C    P0            340W / 400W |  38912MiB / 40960MiB |     97%      Default |
|                                         |                      |             Disabled |
+-----------------------------------------+----------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                               |
|  GPU   GI   CI        PID   Type   Process name                            GPU Memory   |
|        ID   ID                                                             Usage        |
|===========================================================================================|
|    0   N/A  N/A     12345      C   python3                                   21504MiB   |
|    0   N/A  N/A     12988      C   python3                                   17408MiB   |
+-----------------------------------------------------------------------------------------+
"""

SCENARIO_ROGUE_PROCESS = """\
Wed Jul 22 15:03:21 2026
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 535.104.05             Driver Version: 535.104.05   CUDA Version: 12.2        |
|-----------------------------------------+----------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |         Memory-Usage | GPU-Util  Compute M. |
|                                         |                      |               MIG M. |
|===========================================+======================+======================|
|   0  NVIDIA A100-SXM4-40GB          On  | 00000000:00:1E.0 Off |                    0 |
| N/A   51C    P0            120W / 400W |  12800MiB / 40960MiB |     33%      Default |
|                                         |                      |             Disabled |
+-----------------------------------------+----------------------+----------------------+

+-----------------------------------------------------------------------------------------+
| Processes:                                                                               |
|  GPU   GI   CI        PID   Type   Process name                            GPU Memory   |
|        ID   ID                                                             Usage        |
|===========================================================================================|
|    0   N/A  N/A     12345      C   python3                                    6400MiB   |
|    0   N/A  N/A     31402      C   unknown_miner                              6400MiB   |
+-----------------------------------------------------------------------------------------+
"""

SCENARIOS = {
    "normal": SCENARIO_NORMAL,
    "high_memory": SCENARIO_HIGH_MEMORY,
    "rogue_process": SCENARIO_ROGUE_PROCESS,
}

# Process names considered normal on an ML/AI training or inference box.
# Anything holding GPU memory that ISN'T one of these gets flagged for a
# human to take a second look at -- it doesn't necessarily mean malware, but
# it's not something this detector was told to expect either.
DEFAULT_ALLOWED_PROCESSES = {"python3", "python", "python.exe"}

DEFAULT_MEM_THRESHOLD_PCT = 85.0


def get_nvidia_smi_text(simulate, scenario):
    """Return `nvidia-smi`-style text -- either a built-in fixture (simulate
    mode, works with no GPU present) or real output from the `nvidia-smi`
    binary via subprocess (requires an actual NVIDIA GPU + driver)."""
    if simulate:
        if scenario not in SCENARIOS:
            raise ValueError(
                f"Unknown scenario '{scenario}'. Choices: {', '.join(SCENARIOS)}"
            )
        return SCENARIOS[scenario]

    try:
        result = subprocess.run(
            ["nvidia-smi"], capture_output=True, text=True, check=True
        )
        return result.stdout
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        raise RuntimeError(
            "Could not run a real `nvidia-smi` on this machine "
            f"({exc}). Re-run with --simulate to use fixture data instead."
        ) from exc


def parse_driver_and_cuda(text):
    """Extract (driver_version, cuda_version) from the nvidia-smi header
    banner line, e.g. '... Driver Version: 535.104.05   CUDA Version: 12.2 ...'."""
    match = re.search(
        r"Driver Version:\s*([\d.]+)\s+CUDA Version:\s*([\d.]+)", text
    )
    if not match:
        return None, None
    return match.group(1), match.group(2)


def parse_gpu_stats(text):
    """Extract per-GPU stats: index, name, utilization %, memory used/total
    (MiB). Returns a list of dicts, one per GPU found in the table."""
    # Line 1 of a GPU's two-line block: "|   0  NVIDIA A100-SXM4-40GB    On  | ..."
    name_line_re = re.compile(r"^\|\s*(\d+)\s+(NVIDIA\s+\S.*?\S)\s{2,}")
    # Line 2 of a GPU's block: "| N/A   45C    P0   68W / 400W |   9200MiB / 40960MiB |     41%   ..."
    stats_line_re = re.compile(
        r"(\d+)MiB\s*/\s*(\d+)MiB\s*\|\s*(\d+)%"
    )

    lines = text.splitlines()
    gpus = []
    pending_index = None
    pending_name = None

    for line in lines:
        name_match = name_line_re.match(line)
        if name_match:
            pending_index = int(name_match.group(1))
            pending_name = name_match.group(2).strip()
            continue

        stats_match = stats_line_re.search(line)
        if stats_match and pending_index is not None:
            gpus.append(
                {
                    "index": pending_index,
                    "name": pending_name,
                    "memory_used_mib": int(stats_match.group(1)),
                    "memory_total_mib": int(stats_match.group(2)),
                    "utilization_pct": int(stats_match.group(3)),
                }
            )
            pending_index = None
            pending_name = None

    return gpus


def parse_processes(text):
    """Extract the process table: PID, process name, GPU memory used (MiB).
    Returns a list of dicts, one per process line found."""
    # e.g. "|    0   N/A  N/A     12345      C   python3          21504MiB   |"
    process_line_re = re.compile(
        r"^\|\s*\d+\s+\S+\s+\S+\s+(\d+)\s+[CG]\s+(\S+)\s+(\d+)MiB"
    )
    processes = []
    for line in text.splitlines():
        match = process_line_re.match(line)
        if match:
            processes.append(
                {
                    "pid": int(match.group(1)),
                    "process_name": match.group(2),
                    "memory_mib": int(match.group(3)),
                }
            )
    return processes


def check_memory_threshold(gpu_stats, threshold_pct=DEFAULT_MEM_THRESHOLD_PCT):
    """Return a list of GPUs whose memory usage is at or above
    `threshold_pct`, each annotated with its computed usage percentage."""
    flagged = []
    for gpu in gpu_stats:
        if gpu["memory_total_mib"] <= 0:
            continue
        pct_used = (gpu["memory_used_mib"] / gpu["memory_total_mib"]) * 100
        if pct_used >= threshold_pct:
            flagged.append({**gpu, "memory_pct_used": round(pct_used, 1)})
    return flagged


def check_unexpected_processes(processes, allowed_names=None):
    """Return the processes whose name is not in `allowed_names`
    (case-insensitive)."""
    if allowed_names is None:
        allowed_names = DEFAULT_ALLOWED_PROCESSES
    allowed_lower = {name.lower() for name in allowed_names}
    return [p for p in processes if p["process_name"].lower() not in allowed_lower]


def run_health_check(text, mem_threshold, allowed_processes):
    """Parse `text` and return a full report dict combining every check."""
    driver_version, cuda_version = parse_driver_and_cuda(text)
    gpu_stats = parse_gpu_stats(text)
    processes = parse_processes(text)

    return {
        "driver_version": driver_version,
        "cuda_version": cuda_version,
        "gpus": gpu_stats,
        "processes": processes,
        "memory_alerts": check_memory_threshold(gpu_stats, mem_threshold),
        "unexpected_processes": check_unexpected_processes(processes, allowed_processes),
    }


def print_report(report, mem_threshold):
    print("=== GPU Health Checker ===")
    print(f"Driver version: {report['driver_version']}   CUDA version: {report['cuda_version']}")
    print()

    for gpu in report["gpus"]:
        pct = (gpu["memory_used_mib"] / gpu["memory_total_mib"]) * 100
        print(
            f"GPU {gpu['index']} ({gpu['name']}): "
            f"utilization {gpu['utilization_pct']}%, "
            f"memory {gpu['memory_used_mib']}MiB / {gpu['memory_total_mib']}MiB "
            f"({pct:.1f}%)"
        )
    print()

    print("Processes holding GPU memory:")
    for proc in report["processes"]:
        print(f"  PID {proc['pid']:<8} {proc['process_name']:<16} {proc['memory_mib']}MiB")
    print()

    if report["memory_alerts"]:
        print(f"MEMORY ALERT (threshold {mem_threshold}%):")
        for gpu in report["memory_alerts"]:
            print(
                f"  -> GPU {gpu['index']} is at {gpu['memory_pct_used']}% of VRAM "
                f"({gpu['memory_used_mib']}MiB / {gpu['memory_total_mib']}MiB)"
            )
    else:
        print(f"No GPU is above the {mem_threshold}% memory threshold.")
    print()

    if report["unexpected_processes"]:
        print("UNEXPECTED PROCESS ALERT:")
        for proc in report["unexpected_processes"]:
            print(
                f"  -> PID {proc['pid']} ('{proc['process_name']}') is holding "
                f"{proc['memory_mib']}MiB of GPU memory and is not on the allowed-process list."
            )
        print("     -> Confirm what this process actually is before assuming it's fine.")
    else:
        print("No unexpected processes found holding GPU memory.")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="GPU Health Checker -- parses nvidia-smi output.")
    parser.add_argument(
        "--simulate",
        action="store_true",
        help="Use built-in fixture data instead of a real nvidia-smi call (no GPU required).",
    )
    parser.add_argument(
        "--scenario",
        default="high_memory",
        choices=sorted(SCENARIOS),
        help="Which simulated scenario to use (only relevant with --simulate). Default: high_memory.",
    )
    parser.add_argument(
        "--mem-threshold",
        type=float,
        default=DEFAULT_MEM_THRESHOLD_PCT,
        help=f"Flag a GPU if its memory usage is at or above this percent (default {DEFAULT_MEM_THRESHOLD_PCT}).",
    )
    parser.add_argument(
        "--allowed-processes",
        default=",".join(sorted(DEFAULT_ALLOWED_PROCESSES)),
        help="Comma-separated list of process names considered normal on this box.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    allowed_processes = {name.strip() for name in args.allowed_processes.split(",") if name.strip()}

    try:
        text = get_nvidia_smi_text(args.simulate, args.scenario)
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    report = run_health_check(text, args.mem_threshold, allowed_processes)
    print_report(report, args.mem_threshold)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
