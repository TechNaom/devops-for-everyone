# Exercise — Session 2.5: GPU & CUDA Environment Basics

## GPU Health Checker

**Goal:** Turn `nvidia-smi` from something you eyeball into something you can script. You'll parse `nvidia-smi`'s default text output and flag two conditions a real GPU-ops team actually watches for: GPU memory usage above a threshold, and a process holding GPU memory whose name isn't on an "expected process" allowlist.

### Instructions

1. Open `starter.py`
2. Fill in the four TODOs:
   - `parse_driver_and_cuda(text)` — extract the driver version and max supported CUDA version from the header banner
   - `parse_gpu_stats(text)` — extract per-GPU utilization % and memory used/total from the GPU table
   - `parse_processes(text)` — extract PID, process name, and GPU memory used from the process table
   - `check_memory_threshold(gpu_stats, threshold_pct)` — flag any GPU at or above the threshold
   - `check_unexpected_processes(processes, allowed_names)` — flag any process not on the allowlist
3. Run it: `python starter.py --simulate` (no GPU, no driver, and no third-party libraries needed — pure Python standard library, runs completely offline)

### Why `--simulate` exists

You do not need a real NVIDIA GPU to do this exercise. `--simulate` feeds the parser fixture text that is byte-for-byte the same shape as real `nvidia-smi` output — header banner, GPU stats table, process table — for three scenarios:

- `normal` — a single healthy job, memory usage well under threshold, no unexpected processes.
- `high_memory` — a GPU sitting at 95% VRAM usage, which should trip the memory-threshold check.
- `rogue_process` — a `python3` job plus a process called `unknown_miner` holding equal memory, which should trip the unexpected-process check.

Switch scenarios with `--scenario normal`, `--scenario high_memory`, or `--scenario rogue_process`. If you omit `--simulate` entirely, the script tries to shell out to a real `nvidia-smi` binary via `subprocess` — which will fail cleanly with a clear message on a machine with no GPU, which is exactly what you'd expect and is handled on purpose, not a bug.

### What "done well" looks like

- Run `python starter.py --simulate --scenario normal` — no memory alert, no unexpected-process alert.
- Run `python starter.py --simulate --scenario high_memory` — a memory alert naming GPU 0 at roughly 95%.
- Run `python starter.py --simulate --scenario rogue_process` — an unexpected-process alert naming PID 31402 (`unknown_miner`).
- Try `python starter.py --simulate --scenario high_memory --mem-threshold 99` — the alert should disappear, since the threshold now sits above the actual usage. This is the sanity check that your threshold comparison is actually using the argument, not a hardcoded number.

### Free/open path

Entirely offline in `--simulate` mode — no API calls, no keys, nothing to sign up for, and no GPU required. If you happen to have a real NVIDIA GPU with drivers installed, running the script without `--simulate` will parse the real output of `nvidia-smi` on your machine — a nice way to confirm your parser handles the real thing, not just the fixtures.

### Debug the Reasoning

A teammate says: "the health checker didn't flag anything, so the GPU must be fine." What's a real GPU problem this two-check detector (memory threshold + a fixed process allowlist) would **not** catch, even though something was genuinely wrong? (Hint: think about Part 3 of the chapter — what does this detector tell you about whether the GPU is even being *used* at all, versus just what's holding memory on it?)

<details>
<summary>Click to reveal a model answer</summary>

This detector only looks at memory usage and process identity — it never checks GPU utilization at all. A job that silently fell back to CPU execution because of a driver/CUDA/framework mismatch (Part 3 of the chapter) would show 0% utilization while still potentially holding some GPU memory from a partial initialization, or holding none at all — and neither the memory-threshold check nor the unexpected-process check would ever fire, because both conditions being "clean" says nothing about whether the GPU was actually doing the work. A detector that isn't firing means "the specific things we told it to check haven't crossed their thresholds," not "this workload is using the GPU correctly." That's exactly why the project extension for this session adds utilization tracked over time as its own independent signal.
</details>

## Solution

See `codebase/solutions/week-02/session-2.5/` for a complete, runnable reference implementation.
