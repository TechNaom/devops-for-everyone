"""
Reference solution -- Session 2.5: GPU & CUDA Environment Basics

GPU Utilization Trend Tracker (Pro-path project)

The exercise's GPU Health Checker looks at a single `nvidia-smi` snapshot.
A real cost-conscious architect cares about something a single snapshot can't
show at all: a GPU that never crashes, never falls back to CPU, and never
trips a memory-threshold alert -- but sits at low utilization for a long
stretch of time, which is a real signal of wasted spend on expensive
hardware, not a correctness bug. This project extends the parser to track
utilization across MULTIPLE simulated snapshots and flag a sustained-but-low
utilization pattern.

This is a preview of a FinOps-for-AI concern, not the full treatment --
Week 11's FinOps content covers GPU cost optimization in depth. The point
here is narrower: a health checker that only looks at one moment in time
cannot see a trend, and "not broken" is a different claim from "not wasted."

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py --scenario underutilized
Run: python solution.py --scenario healthy
"""

import argparse
import re

# --- Fixture data ------------------------------------------------------------
# Each scenario is a series of simulated nvidia-smi snapshots taken 5 minutes
# apart. Only the single line that carries utilization/memory is templated in
# per-snapshot -- realistic enough to parse with the same regex approach as
# the exercise, without repeating the entire ASCII table eight times over.

SNAPSHOT_TEMPLATE = """\
+-----------------------------------------------------------------------------------------+
| NVIDIA-SMI 535.104.05             Driver Version: 535.104.05   CUDA Version: 12.2        |
|===========================================+======================+======================|
|   0  NVIDIA A100-SXM4-40GB          On  | 00000000:00:1E.0 Off |                    0 |
| N/A   {temp}C    P0            {power}W / 400W |  {mem_used}MiB / 40960MiB |     {util}%      Default |
+-----------------------------------------------------------------------------------------+
"""

# (label, utilization_pct, mem_used_mib, temp_c, power_w) per 5-minute sample.
# "underutilized": a job that reserved the GPU but is mostly idle -- classic
# wasted-spend pattern (e.g. a data-loading bottleneck starving the GPU, or a
# notebook left attached to a GPU instance long after real work finished).
SCENARIO_UNDERUTILIZED = [
    ("00:00", 8, 6200, 39, 85),
    ("00:05", 12, 6400, 40, 92),
    ("00:10", 6, 6100, 39, 80),
    ("00:15", 9, 6300, 40, 88),
    ("00:20", 11, 6350, 40, 90),
    ("00:25", 7, 6150, 39, 82),
    ("00:30", 10, 6250, 40, 86),
    ("00:35", 8, 6200, 39, 84),
]

# "healthy": utilization genuinely varies with real batch-to-batch work, and
# never sits in a long low-utilization streak.
SCENARIO_HEALTHY = [
    ("00:00", 78, 34200, 61, 320),
    ("00:05", 85, 35800, 63, 340),
    ("00:10", 22, 12100, 48, 140),
    ("00:15", 91, 37200, 65, 355),
    ("00:20", 88, 36500, 64, 350),
    ("00:25", 76, 33900, 60, 315),
    ("00:30", 15, 9800, 46, 120),
    ("00:35", 82, 34700, 62, 330),
]

SCENARIOS = {
    "underutilized": SCENARIO_UNDERUTILIZED,
    "healthy": SCENARIO_HEALTHY,
}

# Below this utilization percent counts as "low" for streak purposes.
LOW_UTILIZATION_THRESHOLD_PCT = 15.0

# A streak of at least this many CONSECUTIVE low-utilization snapshots gets
# flagged as sustained under-utilization worth a human looking at.
MIN_SUSTAINED_SNAPSHOTS = 5

SNAPSHOT_INTERVAL_MINUTES = 5


def build_snapshot_text(sample):
    """Render one (label, util, mem_used, temp, power) tuple into
    nvidia-smi-shaped text, the same way a real snapshot would look."""
    _label, util, mem_used, temp, power = sample
    return SNAPSHOT_TEMPLATE.format(temp=temp, power=power, mem_used=mem_used, util=util)


def parse_utilization(text):
    """Extract GPU utilization percent from one nvidia-smi-shaped snapshot.
    Returns None if no utilization figure is found."""
    match = re.search(r"(\d+)MiB\s*/\s*\d+MiB\s*\|\s*(\d+)%", text)
    if not match:
        return None
    return int(match.group(2))


def compute_utilization_series(snapshots):
    """Given a list of (label, util, mem_used, temp, power) tuples, render
    and parse each one, and return a list of (label, utilization_pct)."""
    series = []
    for sample in snapshots:
        label = sample[0]
        text = build_snapshot_text(sample)
        util = parse_utilization(text)
        series.append((label, util))
    return series


def detect_sustained_low_utilization(
    series,
    threshold_pct=LOW_UTILIZATION_THRESHOLD_PCT,
    min_consecutive=MIN_SUSTAINED_SNAPSHOTS,
):
    """Find the longest run of consecutive snapshots at or below
    `threshold_pct`. Return a dict:
        {"longest_streak": int, "streak_start_label": str or None,
         "flagged": bool}
    `flagged` is True if the longest streak is >= `min_consecutive`.
    """
    longest_streak = 0
    longest_start_label = None

    current_streak = 0
    current_start_label = None

    for label, util in series:
        if util is not None and util <= threshold_pct:
            if current_streak == 0:
                current_start_label = label
            current_streak += 1
            if current_streak > longest_streak:
                longest_streak = current_streak
                longest_start_label = current_start_label
        else:
            current_streak = 0
            current_start_label = None

    return {
        "longest_streak": longest_streak,
        "streak_start_label": longest_start_label,
        "flagged": longest_streak >= min_consecutive,
    }


def print_report(series, result, threshold_pct, min_consecutive):
    print("=== GPU Utilization Trend Tracker ===")
    print(f"Snapshots analyzed: {len(series)} (5-minute intervals)")
    print()
    print("Time      Utilization")
    for label, util in series:
        print(f"{label:<9} {util}%")
    print()

    valid_utils = [u for _, u in series if u is not None]
    avg_util = sum(valid_utils) / len(valid_utils) if valid_utils else 0.0
    print(f"Average utilization: {avg_util:.1f}%")
    print(
        f"Longest sustained low-utilization streak: {result['longest_streak']} "
        f"consecutive snapshots below {threshold_pct:.0f}%"
    )
    print()

    if result["flagged"]:
        duration_minutes = result["longest_streak"] * SNAPSHOT_INTERVAL_MINUTES
        print("ALERT: sustained low GPU utilization detected.")
        print(
            f"-> This GPU has been running below {threshold_pct:.0f}% utilization for "
            f"{result['longest_streak']} consecutive samples (~{duration_minutes} minutes), "
            f"starting at {result['streak_start_label']}."
        )
        print(
            "   That's a cost signal, not a correctness bug -- the job isn't crashing or"
        )
        print(
            "   falling back to CPU, it's just not using the hardware it's allocated."
        )
        print(
            "   Worth a look before assuming this instance size is justified (Week 11's"
        )
        print("   FinOps content covers this trade-off in full).")
    else:
        print(f"No sustained low-utilization streak of {min_consecutive}+ snapshots found.")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="GPU Utilization Trend Tracker -- flags sustained low utilization across snapshots."
    )
    parser.add_argument(
        "--scenario",
        default="underutilized",
        choices=sorted(SCENARIOS),
        help="Which simulated multi-snapshot scenario to use. Default: underutilized.",
    )
    parser.add_argument(
        "--low-threshold",
        type=float,
        default=LOW_UTILIZATION_THRESHOLD_PCT,
        help=f"Utilization percent at or below which a snapshot counts as 'low' (default {LOW_UTILIZATION_THRESHOLD_PCT}).",
    )
    parser.add_argument(
        "--min-consecutive",
        type=int,
        default=MIN_SUSTAINED_SNAPSHOTS,
        help=f"Minimum consecutive low snapshots to trigger the alert (default {MIN_SUSTAINED_SNAPSHOTS}).",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    snapshots = SCENARIOS[args.scenario]

    series = compute_utilization_series(snapshots)
    result = detect_sustained_low_utilization(series, args.low_threshold, args.min_consecutive)
    print_report(series, result, args.low_threshold, args.min_consecutive)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
