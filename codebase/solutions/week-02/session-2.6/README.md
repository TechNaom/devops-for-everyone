# Solution: Host-Readiness Audit Tool (Bash + Python)

This is the polished, worked version of the Session 2.6 exercise. The checks it runs are functionally the same as the exercise scaffold — the real difference, deliberately, is the **report format**, which is the whole point of Part 3 ("done well vs. done technically") in the lesson.

## What changed from the exercise scaffold

1. **Grouped, categorized output.** Every check is tagged `standard-service` or `gpu-workload` when it's recorded, and the report prints two clearly labeled sections instead of one undifferentiated list — so a reader can jump straight to "is the GPU side ready" without reading through port/package/permission detail they don't currently care about.
2. **A single, unambiguous verdict line.** The report ends with `Summary: N/M checks passed` followed by one `READY` / `NOT READY` line — the two lines a reader in a hurry actually needs, without having to tally FAILs themselves.
3. **The exit code always matches the verdict.** `exit 1` on any failure, `exit 0` only if every check — including the delegated GPU check — passed. This is what makes it safe to drop straight into a CI job or onboarding pipeline: `./check_host_readiness.sh || alert_oncall`.

## Running it

```bash
chmod +x check_host_readiness.sh check_gpu_readiness.py

# Full audit, GPU sub-check simulated (works on any machine, no GPU needed):
./check_host_readiness.sh --simulate-gpu --dir /tmp --min-disk-gb 1

# Full audit against real hardware:
./check_host_readiness.sh --port 8080 --packages "git curl python3" --dir /srv/myapp --min-disk-gb 20

# GPU component on its own:
python3 check_gpu_readiness.py --simulate
python3 check_gpu_readiness.py
```

## Sample output (simulated GPU, run from a machine with no systemd)

```
=== Host Readiness Report ===

-- Standard-service readiness --
  [PASS] port 8080 is free                             no listener found on port 8080
  [PASS] required packages installed                   all of: git curl python3
  [PASS] target directory ready (/tmp)                 exists and is writable by current user
  [FAIL] systemd available to manage the service       systemctl not found -- this host has no systemd to manage the service as a unit
  [PASS] sufficient free disk space (1 GB)             67 GB free at /tmp

-- GPU-workload readiness --
  [PASS] GPU workload readiness                        check_gpu_readiness.py reported all sub-checks passed

-- GPU check detail (from check_gpu_readiness.py) --
  [PASS] nvidia-smi present and responding: nvidia-smi found and responding (simulated: 1x GPU, driver 535.104.05)
  [PASS] sufficient disk space for model artifacts: 512.0 GB free at /tmp, need 1.0 GB (simulated)
  GPU readiness: all checks passed

==============================================
Summary: 5/6 checks passed
Result:  NOT READY -- fix the FAIL items above before onboarding this host.
```

Notice the report tells you *immediately* which category has the problem (standard-service, specifically the systemd check) without needing to read every line — that's the "done well" bar from the lesson, applied.

## Design notes / judgment calls

- **The Bash-side disk-space check and the Python-side disk-space check are intentionally not the same check.** The Bash check verifies basic free space at the service's working directory (an OS-level health signal any service needs); the Python check verifies space specifically at the path model artifacts will land, against a threshold sized for that purpose. On a real host these might be the same path and the same number, or they might not — the tool doesn't assume they are.
- **`GPU_DETAIL` is printed even when everything passes**, not just on failure. An operator confirming a *successful* onboarding still benefits from seeing exactly what the GPU sub-check found (driver version, free space) as a record of what "ready" meant at onboarding time.
- **The report groups checks by category, but a check's underlying pass/fail logic never changed** between the exercise scaffold and this solution — this was a deliberate choice to keep the "done well vs. done technically" lesson honest: the difference really is only in the report, not in quietly making the checks themselves smarter too.
