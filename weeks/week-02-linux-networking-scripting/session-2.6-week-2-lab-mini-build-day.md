# Session 2.6: Week 2 Lab — Mini Build Day

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live build session + self-paced extension + quiz
**Reading time:** ~15 minutes (this session is mostly building, not reading)

---

## Why this chapter exists

Five sessions in, you've picked up a real Linux toolbox (processes, systemd, permissions, packages), a working mental model of TCP/IP, DNS, and load balancers, a set of Bash patterns that don't quietly break in production, enough Python to write operational tooling instead of application code, and the basics of a GPU/CUDA environment on top of standard Linux ops. Today, none of that is new information. Today is about *proving to yourself* it connects — by building one small, real tool: a host-readiness auditor a DevOps engineer would actually run before onboarding a new machine into a fleet.

That phrase — "before onboarding a new machine into a fleet" — is the whole reason this build exists, not just a framing device. Every real infrastructure team eventually gets burned by the same story: a new host gets added, everyone assumes it's ready because it looks like the others, and three weeks later someone discovers the required package was never installed, or the port the service needs is already taken by something else, or the box has a GPU but no working driver. Nobody wrote that gap down anywhere; nobody checked before the fact. A host-readiness audit tool is the boring, unglamorous artifact that turns "we assume this box is ready" into "we know this box is ready, because a script just told us so, and here's the report."

This lab also gives you your first real occasion this program to make a decision every working engineer makes constantly and rarely narrates out loud: which language does *this* sub-check belong in? Not "Bash vs. Python" as a religious debate — as a concrete, checkable engineering call, made once per check, based on what each language is actually good at.

---

## Part 1: System Design — What the Finished Build Actually Looks Like

Before touching a keyboard, look at what "done" is supposed to look like. The finished tool audits a host against two separate readiness profiles, because a host being ready to run a standard web service and a host being ready to run a GPU workload are genuinely different claims, checked by genuinely different means.

**Standard-service readiness** — the questions you'd ask about any Linux box before putting a normal application on it:

1. **Is the target port free?** If the service is going to bind to, say, port 8080, something already listening there is an onboarding-day surprise that should be caught before the service ever tries to start, not discovered from a crash log afterward.
2. **Are the required packages installed?** Not "probably installed because this looks like every other box" — actually checked, per package, with a clear list of what's missing if anything is.
3. **Does the target directory have correct permissions?** The service needs somewhere to write logs, sockets, or state. A directory that exists but isn't writable by the service's user fails in a way that's maddening to debug after the fact and trivial to catch before.
4. **Is a systemd-manageable service concept present?** Is `systemctl` even available on this host, so the service can be installed and supervised as a real unit rather than a stray background process nobody restarts after a reboot?

**GPU-workload readiness** — the questions specific to a box that's also expected to run GPU work, layered on top of everything above:

1. **Does `nvidia-smi` exist and run successfully?** Session 2.5 established this as the front door to "does this box actually have a working GPU stack" — a driver that's installed but broken, or simply absent, shows up here immediately.
2. **Is there enough free disk space for model artifacts?** Model weights are large, and "the box has disk space" is not the same claim as "the box has enough disk space for the specific thing about to be copied onto it." This check takes an explicit minimum, not a vague eyeball.

Every check in both profiles reports its own pass/fail, independently — the tool never collapses six different questions into one ambiguous "OK/not OK." That design choice is what makes the final report actually useful under time pressure: an operator scanning it can tell in one glance not just *whether* the host is ready, but *which specific thing* is wrong if it isn't.

<!-- what-is -->
> **What is... a "readiness audit," concretely?**
> A readiness audit is not a monitoring tool and not a test suite. It runs once, at onboarding time, against a specific host, and answers one question: is this machine currently in a state where it's safe to hand it a workload? It's deliberately narrow — it doesn't check application logic, it doesn't check the network beyond "is this port free," and it doesn't try to fix anything it finds. It reports. A human (or a follow-up automation step) decides what to do with a FAIL.

---

## Part 2: The Build, Step by Step

The build has two files that call each other, and the fact that there are two files — not one — is itself the design decision this session is teaching.

**Step 1 — Decide the split, and defend it out loud.** Bash owns `check_host_readiness.sh`: the OS-level checks (port, packages, directory permissions, systemd, general disk space). These are all things Bash is genuinely good at — they're one-liners against `ss`, `command -v`, `test -w`, and `df`, and wrapping them in Python would just be re-implementing shell plumbing in a less natural language. Python owns `check_gpu_readiness.py`: the GPU-readiness check, because it needs more structure than a shell one-liner comfortably gives you — parsing `nvidia-smi`'s output, comparing numeric thresholds cleanly, and (critically) supporting a `--simulate` flag with real argument parsing rather than a pile of shell case statements. Neither choice is about one language being "better" — it's about which tool fits the shape of the specific sub-problem.

**Step 2 — Build the GPU-readiness component first, since Bash will depend on it.** `check_gpu_readiness.py` runs two checks: does `nvidia-smi` exist and respond, and is there enough free disk space at a given path for model artifacts. It reuses exactly the simulate-mode pattern from Session 2.5's exercise: a `--simulate` flag that fabricates a plausible successful GPU response instead of ever touching a real `nvidia-smi` binary, so the whole tool is testable on a laptop with no GPU at all.

```python
def check_nvidia_smi(simulate: bool):
    if simulate:
        return True, "nvidia-smi found and responding (simulated: 1x GPU, driver 535.104.05)"

    nvidia_smi_path = shutil.which("nvidia-smi")
    if not nvidia_smi_path:
        return False, "nvidia-smi not found on PATH -- no NVIDIA driver appears to be installed"

    result = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
        capture_output=True, text=True, timeout=10,
    )
    if result.returncode != 0:
        return False, f"nvidia-smi exited with code {result.returncode}: {result.stderr.strip()}"
    return True, f"nvidia-smi found and responding ({result.stdout.strip().splitlines()[0]})"
```

Notice this script doesn't just print text and exit — every check returns a clean `(passed, message)` pair, the script prints a `[PASS]`/`[FAIL]` line per check, and the process exit code is 0 only if every check passed. That exit code is what makes the next step possible.

**Step 3 — Build the Bash entry point, calling Python as one more check.** `check_host_readiness.sh` runs its own OS-level checks the same way — each one recorded as a name, a PASS/FAIL, and a message — and then, as its final check, shells out to the Python script and treats its exit code exactly like any other check's result:

```bash
gpu_output=$(python3 "$GPU_SCRIPT" "${gpu_args[@]}" 2>&1)
gpu_status=$?

if [ "$gpu_status" -eq 0 ]; then
  record "GPU workload readiness" "PASS" "check_gpu_readiness.py reported all sub-checks passed"
else
  record "GPU workload readiness" "FAIL" "check_gpu_readiness.py reported a failure -- see details below"
fi
```

This is the whole point of the Bash/Python split made concrete: from the Bash script's perspective, the Python component is just another check that returns pass or fail — it doesn't matter to the caller that this particular check happens to be implemented in a different language. That's what "choosing the right tool for each sub-check" actually looks like in a real script, as opposed to a slogan: a clean process-boundary contract (exit code + printed detail) so the two languages compose without either one needing to know the other's internals.

**Step 4 — Wire `--simulate-gpu` through the Bash entry point.** The Bash script accepts its own `--simulate-gpu` flag and passes `--simulate` straight through to the Python call. This is deliberate: it means the *entire* tool — both languages, both readiness profiles — can be exercised end to end with a single command on a machine with no GPU, which is exactly what makes this buildable and testable as a lab exercise rather than something you can only try once you happen to have GPU hardware in front of you.

**Step 5 — Build the report, not just the checks.** Running every check is necessary but not sufficient — Part 3 covers why the report format is where most of the actual engineering judgment in this lab lives.

<!-- go-deeper -->
> **Go Deeper: why exit codes, not just printed text, are the real contract**
> A shell script that only prints "FAIL" somewhere in its output is invisible to any automation wrapped around it — a CI job, a fleet-onboarding pipeline, a cron job emailing an on-call channel — unless something parses its text output, which is fragile and eventually breaks when the wording changes. A non-zero exit code is a stable, machine-checkable signal that doesn't care about wording at all. Building `check_gpu_readiness.py` to exit 1 on any failure is what lets `check_host_readiness.sh` treat it as "just another check" with a one-line `if [ "$gpu_status" -eq 0 ]`, and it's what would let a future CI job treat the whole audit the same way with `./check_host_readiness.sh || fail_the_pipeline`.

---

## Part 3: "Done Well" vs. "Done Technically"

It's entirely possible to write a script that technically runs every check described in Part 1 and still produces something nobody would actually want to run before onboarding a host.

**Done technically (passes, but misses the point):** The script runs all six checks and prints a line of text for each one, in whatever order they happened to execute, with no visual distinction between a pass and a failure beyond reading the sentence carefully. There's no summary line at the end — to find out whether the host is ready, a human has to read every line and mentally tally the failures themselves. The script always exits 0, regardless of what it found, because nobody thought about the exit code as part of the deliverable. Buried in the middle of forty lines of output, a single `FAIL` on the port check is exactly as visually loud as every `PASS` around it — which means it's exactly the kind of thing a tired on-call engineer skims past at 2 a.m.

**Done well (the actual goal):** Every check reports a clear `[PASS]` or `[FAIL]` tag, grouped by what it's actually checking for (standard-service readiness vs. GPU-workload readiness) rather than dumped in arbitrary execution order, so a reader can jump straight to the section they care about. There's one summary line at the very end — `Summary: 5/6 checks passed` — and one final verdict — `READY` or `NOT READY` — so a reader in a hurry can get the entire answer from the last two lines without reading anything above them. And critically, the script's exit code matches that verdict: a genuine failure makes the whole tool exit non-zero, so it can be dropped straight into a CI job or an onboarding pipeline as a real gate, not just a report a human has to remember to read.

The gap between these two versions isn't more checks or cleverer detection logic — every check in both versions can be functionally identical. The difference is entirely in whether the *output* was designed as something a real engineer would want to read under time pressure, and whether the *exit code* was designed as something a real pipeline could depend on. A script that runs every check correctly but reports them as a wall of undifferentiated text has all the substance of a good audit and none of the usability — which, in practice, means it gets run once, ignored, and never trusted again.

<!-- quick-recap -->
> **Quick recap**
> - Running every check is necessary but not sufficient — the report format is part of the deliverable, not an afterthought.
> - A scannable report groups by category and ends in one summary line and one verdict.
> - The process exit code has to match the verdict, or the tool can't be trusted by anything automated that calls it.

---

## Part 4: Reflection — What Clicked, What's Still Fuzzy

Before moving into Week 3, take five honest minutes (genuinely worth doing, not a suggested platitude) to answer these for yourself:

- Could you explain, without looking back at any chapter, *why* the GPU-readiness check lives in Python while the port and package checks live in Bash — not as "Python is better," but as a specific claim about what each sub-check needs? If this feels shaky, re-read Part 2's Step 1.
- When you ran the tool with `--simulate-gpu` versus without it on a machine with no real GPU, did the difference in output make sense to you immediately? If it didn't, that's worth tracing — it usually means the boundary between "what the tool checked" and "what the tool fabricated for testability" isn't as clear in your head as it needs to be before you'd trust this pattern on a real fleet.
- Did building the report format feel like the "easy part" you rushed through, or did you actually stop and ask what a tired on-call engineer would want to see first? That instinct — treating output design as real engineering work, not an afterthought — is exactly what Part 3 is testing, and it's a genuinely common blind spot.

This isn't busywork. The single best predictor of struggling with CI pipeline design (Week 3) is carrying forward an unexamined assumption that "the script ran" and "the script's output can be trusted by something else automatically" are the same claim. They aren't, and this lab is the first place in the program where that gap becomes concrete and checkable.

---

## Points to Remember

- **A host-readiness audit answers one narrow question well** — is this specific machine safe to hand a specific workload, right now — rather than trying to be a general-purpose monitoring tool.
- **Standard-service readiness and GPU-workload readiness are different claims**, checked by different means: port/package/permission/systemd checks for the former, `nvidia-smi` plus artifact-disk-space checks for the latter.
- **Choosing Bash vs. Python per sub-check is a real engineering decision**, made once per check based on what that check actually needs (a shell one-liner vs. structured parsing and argument handling) — not a stylistic preference applied uniformly.
- **A clean process-boundary contract (exit code + printed detail) is what lets two languages compose safely.** The Bash script treats the Python script's exit code exactly like any other check's result.
- **The report format is part of the deliverable, not an afterthought.** Grouped output, a single summary line, and an exit code that matches the verdict are what separate a script that technically works from a tool a real engineer would actually run.

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.6-quiz.md`](../../assessments/quizzes/week-02/session-2.6-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.6-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.6-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through how you'd decide, for a new operational check, whether it belongs in a Bash script or a Python script."*
2. *"Your host-readiness tool passes every check but the on-call engineer says they don't trust it. What's most likely wrong, and how would you find out?"*
3. *"Why does a `--simulate` mode belong in the tool itself rather than only in a separate test file?"*
4. *"A teammate's version of this audit always exits 0, no matter what it finds. What's broken about that, concretely, and what would you tell them to fix?"*
5. *"You're asked to extend this tool to check network reachability to an internal package mirror, in addition to everything it checks today. Which file does that check belong in, and why?"*

The full Week 2 written exam, covering all six sessions, is in [`assessments/written-exams/week-02-exam.md`](../../assessments/written-exams/week-02-exam.md).

## Core path — guided activity

Build the full tool described in Part 2: `check_host_readiness.sh` calling `check_gpu_readiness.py`, both runnable with `--simulate-gpu` / `--simulate` on a machine with no real GPU. Full starter scaffold: [`codebase/exercises/week-02/session-2.6/`](../../codebase/exercises/week-02/session-2.6/).

## Pro path — extended challenge

Extend the tool with a third readiness profile of your own design — for example, "network-service readiness" (DNS resolution works, a specific outbound port isn't blocked by a firewall) using Session 2.2's networking material — and write a short paragraph arguing where you drew the new check's Bash/Python boundary, and why. This is the same tool-selection judgment from Part 2, applied to a check you designed yourself rather than one this chapter handed you.

## What's next

**Week 3: Continuous Integration** begins next. The instinct this lab is building — a check that reports pass/fail cleanly and exits non-zero on failure so something automated can depend on it — is exactly the contract a CI pipeline's build steps need to honor, and Week 3 is where that contract gets a whole pipeline built around it.
