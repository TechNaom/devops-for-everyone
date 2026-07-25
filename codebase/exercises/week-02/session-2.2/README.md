# Exercise: Connectivity Health-Check Tool

**Session:** 2.2 — Networking Fundamentals
**Format:** Python, standard library only — ~30–40 minutes
**Files:** `healthcheck.py` (fill in the TODOs), `targets.txt` (sample targets to test against)

---

## Why this exercise

Part 4 of the lesson walked through the real debugging order for "it's up but nobody can reach it": DNS → routing → load-balancer health → firewall → the application itself. The very first practical check in that chain — before you even open a browser — is almost always "can I get a raw TCP connection to this host and port at all?" That's exactly what a load balancer's own health check does continuously, and it's exactly what you're building here: a small, real diagnostic tool, not a toy.

## The task

Open `healthcheck.py`. The CLI parsing, target-file loading, and report printing are done for you — your job is the actual networking logic, marked with four TODOs:

1. **`parse_target`** — parse a `"host:port"` string into a validated `(host, port)` tuple, raising `ValueError` with a clear message on anything malformed (empty string, missing colon, non-numeric or out-of-range port).
2. **`check_tcp`, connection attempt** — use `socket.create_connection((host, port), timeout=timeout)` as a context manager, timing the attempt with `time.monotonic()` so you can report latency in milliseconds.
3. **`check_tcp`, exception handling** — distinguish a DNS failure (`socket.gaierror`, don't retry) from a real connection failure (`socket.timeout`, `ConnectionRefusedError`, `OSError` — retry up to the configured attempt count, with a short sleep between attempts).
4. **`check_tcp`, final result** — return a `CheckResult` with `up=False`, `latency_ms=None`, and a human-readable `error` describing what happened, once retries are exhausted.

Once it's filled in:

```
python healthcheck.py example.com:80 example.com:9999 127.0.0.1:22
python healthcheck.py --file targets.txt --timeout 2 --retries 2
```

## What "done" looks like

- Running against `targets.txt` produces a clean table: `UP` targets show a latency in milliseconds; `DOWN` targets show a specific reason (timeout, connection refused, or DNS resolution failure) instead of a raw traceback.
- A target with a bad hostname (like `this-host-should-not-resolve.invalid:80`) is correctly reported as a **DNS** failure, distinct from a target that resolves fine but refuses the connection or times out — these are genuinely different failure modes and the tool's output should make that difference visible, exactly like the layered debugging chain in Part 4 treats them as different steps.
- The tool exits with a non-zero status code if any target is unreachable, so it could realistically be wired into a script or CI check.
- No external dependencies — `socket`, `argparse`, `time`, `sys`, and `dataclasses` from the standard library are all you need.

## Try it against something real

- `python healthcheck.py 127.0.0.1:22` (or whatever port your local SSH/dev server listens on) should report `UP` if something's actually listening there, `DOWN` otherwise.
- `python healthcheck.py example.com:80 example.com:443 example.com:9999` should show two `UP` results and one `DOWN` (port 9999 isn't a service example.com runs) — a good way to confirm your retry/timeout logic behaves sensibly against a real host.

## Checking your work

Compare your implementation against the reference solution in [`codebase/solutions/week-02/session-2.2/`](../../../solutions/week-02/session-2.2/) once you've made a genuine attempt. Your code doesn't need to match exactly — what matters is that DNS failures, timeouts, and refused connections are all handled and reported distinctly, and that a single transient failure doesn't get reported as `DOWN` without honoring the `--retries` setting.

## Pro path

The harder version of this tool — adding DNS resolution timing on top of the TCP check, then using it to reason through what it would have shown during the Part 2 DNS-propagation incident — is this session's project: [`chapters/session-2-2-networking-fundamentals/project/`](../../../../chapters/session-2-2-networking-fundamentals/project/).
