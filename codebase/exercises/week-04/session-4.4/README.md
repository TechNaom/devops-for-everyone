# Exercise — Session 4.4: Packaging Large Model Artifacts

## Model Artifact Downloader

**Goal:** Build the startup-time download pattern from the chapter — the same shape a real init container or startup script uses before a model-serving container starts taking traffic: fetch the artifact, verify its checksum against a known-good value, retry on a mismatch, and fail loudly if every retry is exhausted rather than silently letting a corrupted artifact through.

### Instructions

1. Open `starter.py`.
2. Fill in the one TODO: `download_with_verification(source_path, dest_path, expected_checksum, scenario, max_retries)`. The full requirements are in the function's docstring — in short:
   - Attempt the (simulated) download up to `max_retries` times.
   - After each attempt, compute the checksum of the downloaded file and compare it to `expected_checksum`.
   - On a match: print success and return `True` immediately.
   - On a mismatch: delete the bad file, print a clear message, back off briefly, and try again.
   - If every attempt is exhausted with no match: print a clear failure message and return `False` — never silently treat a corrupted download as good.
3. Run it:
   ```
   python starter.py --scenario clean
   python starter.py --scenario flaky
   python starter.py --scenario always_corrupt
   ```

### Why this is safe and free to run

There are no real network calls, no third-party libraries, and no infrastructure to sign up for — pure Python standard library. "Object storage" is a local `storage/` directory the script creates on first run, containing a small (64 KiB) deterministic stand-in for what would be a multi-gigabyte real model artifact. The "download" is a real, chunked local file copy (with a small artificial delay and a live progress print, so it behaves like a real transfer), and corruption is simulated by deliberately flipping one byte partway through the transfer on certain attempts — the same failure shape a truncated or interrupted multi-gigabyte transfer produces in the real world, just scaled down so this exercise runs in under a second.

### The three scenarios

- `--scenario clean` — the transfer succeeds on the first attempt. Checksum matches immediately.
- `--scenario flaky` — every attempt except the last one is corrupted, simulating a real transient failure (a network blip, a partial write) that clears up on retry. This is the scenario that actually exercises your retry loop.
- `--scenario always_corrupt` — every attempt is corrupted. Retries are exhausted, and the script should exit with a clear failure and a non-zero exit code (`1`) — never claim success on a corrupted artifact.

### What "done well" looks like

- `clean` succeeds on attempt 1/`max_retries` with exit code `0`.
- `flaky` fails on the earlier attempts (with a visible "checksum MISMATCH... retrying" message each time) and succeeds on the final attempt, exit code `0`.
- `always_corrupt` fails every attempt, prints a clear "exhausted N attempts" message, and exits with code `1` — check this with `echo $?` (or `echo %errorlevel%` on Windows cmd) right after running it.
- No corrupted file is ever left behind in `downloaded/` after a failed attempt — each mismatch should delete the bad file before retrying or giving up.

### Debug the Reasoning

A teammate suggests simplifying the retry loop by removing the checksum check on the *final* attempt — "if we've already retried twice, just accept whatever we get, we can't keep trying forever." What's wrong with that reasoning, specifically in terms of what a model-serving container does with a corrupted artifact versus what it does with a container that fails to start?

<details>
<summary>Click to reveal a model answer</summary>

Skipping verification on the last attempt trades a *visible, obvious* failure (the container refuses to start, an alert fires, someone investigates immediately) for an *invisible* one: a corrupted model artifact gets loaded into the serving process anyway, and depending on exactly what's corrupted, the process might load "successfully" from a code perspective and start producing plausible-looking but wrong predictions — with zero errors, zero warnings, and no signal to anyone that anything is wrong. That's strictly worse than the container failing to start, not a reasonable compromise. "We can't retry forever" is a real constraint, but the right response to exhausting retries is failing loudly (non-zero exit, clear log message, let the orchestrator's restart/alerting policy handle it), never silently accepting an unverified artifact just because you're out of attempts.
</details>

## Solution

See `codebase/solutions/week-04/session-4.4/` for a complete, runnable reference implementation.
