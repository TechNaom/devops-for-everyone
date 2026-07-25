# Exercise: Build a Host-Readiness Audit Tool (Bash + Python)

**Session:** 2.6 — Week 2 Lab: Mini Build Day
**Format:** Hands-on build — ~45–60 minutes
**Files provided here:** `check_host_readiness.sh`, `check_gpu_readiness.py`

---

## Why this exercise

A host-readiness audit is something a real DevOps engineer would actually write and use before onboarding a new machine into a fleet — checking that a box is actually ready to run what it's supposed to run, rather than discovering the gap in production three weeks later. This exercise builds exactly that tool, tying together the whole week: Linux fundamentals (2.1), networking (2.2, in the Pro path), shell scripting (2.3), Python for ops (2.4), and GPU/CUDA basics (2.5).

The tool is two files that call each other on purpose:

- **`check_host_readiness.sh`** (Bash) — the entry point. Runs the OS-level checks: is the target port free, are the required packages installed, does the target directory have correct permissions, is `systemctl` available. Then it calls the Python component as its final check.
- **`check_gpu_readiness.py`** (Python) — the GPU-readiness component. Runs two checks: does `nvidia-smi` exist and respond, and is there enough free disk space for model artifacts at a given path. It supports a `--simulate` flag so it (and anything that calls it) is fully testable on a machine with no GPU at all — the same pattern used in Session 2.5's exercise.

## Running it

Both scripts are runnable as-is, right now, with no real GPU required:

```bash
chmod +x check_host_readiness.sh check_gpu_readiness.py

# Run the GPU component on its own, in simulate mode:
python3 check_gpu_readiness.py --simulate

# Run the GPU component for real (will correctly FAIL if no GPU is present):
python3 check_gpu_readiness.py

# Run the full audit, with the GPU sub-check simulated:
./check_host_readiness.sh --simulate-gpu --dir /tmp --min-disk-gb 1

# Run the full audit against a real host (no simulation):
./check_host_readiness.sh --port 8080 --packages "git curl python3" --dir /srv/myapp --min-disk-gb 20
```

`check_host_readiness.sh` options: `--port`, `--packages "pkg1 pkg2"`, `--dir`, `--min-disk-gb`, `--simulate-gpu`, `--gpu-script`.
`check_gpu_readiness.py` options: `--simulate`, `--path`, `--min-disk-gb`.

## The tasks

### Task 1 — Run it end to end in simulate mode

Run the full command above with `--simulate-gpu`. Read every line of output. Confirm you understand which checks are real (actually inspecting this machine) and which one is simulated (the GPU sub-check), and where that boundary is drawn in the code.

### Task 2 — Make a real check fail, on purpose

Pick one OS-level check and force it to fail so you can watch the report change:

- Port check: start a listener on the port you're checking (`python3 -m http.server 8080` in another terminal), then run the audit against port 8080 and confirm it reports FAIL.
- Package check: run `./check_host_readiness.sh --packages "git curl definitely-not-a-real-binary"` and confirm the missing package is named explicitly, not just "some package is missing."
- Directory check: run `./check_host_readiness.sh --dir /root` (or another directory you don't have write access to) and confirm it correctly reports FAIL, not a crash.

### Task 3 — Trace the Bash → Python hand-off

Open `check_host_readiness.sh` and find the `check_gpu_readiness` function. Identify exactly which line captures the Python script's exit code, and confirm for yourself that the Bash script never parses the Python script's printed text to decide pass/fail — only the exit code. Then break this contract on purpose: temporarily edit `check_gpu_readiness.py` to always `sys.exit(0)` regardless of its checks, re-run the full audit, and observe that the Bash script now reports the GPU check as PASS even when it clearly shouldn't be. Undo the edit afterward — this is meant to make the exit-code contract visceral, not to ship a broken script.

### Task 4 — Extend it with a new OS-level check

Add one more OS-level check of your own to `check_host_readiness.sh` — for example, confirming the current user isn't running the whole audit as `root` unnecessarily, or confirming a specific config file exists at a given path. Follow the existing pattern: call `record <name> <PASS|FAIL> <message>` so it shows up in the report automatically.

### Task 5 — Read the GPU component's argument handling

Open `check_gpu_readiness.py` and find where `--simulate` changes behavior in both `check_nvidia_smi` and `check_disk_space`. Notice that simulate mode never calls `subprocess.run` or `shutil.disk_usage` at all — it's not "run the real check and pretend the result is different," it's "skip the real check entirely and fabricate a plausible result." Explain to yourself in one sentence why that distinction matters for making the tool safe to run on a CI runner that has no GPU and possibly very little free disk.

## What "done" looks like

- `./check_host_readiness.sh --simulate-gpu --dir /tmp --min-disk-gb 1` runs cleanly and ends with a clear `READY`/`NOT READY` verdict and a summary line.
- You've watched at least one check genuinely fail (Task 2) and confirmed the report calls it out clearly.
- You can explain, in your own words, why the GPU exit code — not its printed text — is what the Bash script trusts (Task 3).
- You've added at least one new check of your own (Task 4) and seen it appear correctly in the report.

## Checking your work

Compare your extended script against the polished version in [`codebase/solutions/week-02/session-2.6/`](../../../solutions/week-02/session-2.6/), which groups the report by category (standard-service vs. GPU-workload readiness) and has a cleaner, more scannable output format — this is the "done well vs. done technically" gap from the lesson, made concrete. Your Task 4 check won't match anything in the solution, and shouldn't — what matters is whether it follows the same `record()` pattern and shows up correctly in the final report.

## Pro path

See this session's Pro path challenge in the chapter itself: design and add a third readiness profile — for example, network-service readiness using Session 2.2's material (DNS resolution, reachability to an internal dependency) — and write a short paragraph justifying which file (Bash or Python) the new check belongs in, and why.
