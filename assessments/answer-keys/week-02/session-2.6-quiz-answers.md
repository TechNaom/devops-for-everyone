# Session 2.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: C**

The strongest justification is about the specific shape of this sub-problem, not a general claim about either language. Parsing `nvidia-smi --format=csv` output, comparing it against thresholds, and offering a real `--simulate` flag with proper argument parsing is exactly the kind of structured work Python handles more naturally than shell string-matching and `case` statements. A is false (raw execution speed is irrelevant to a one-shot check like this). B is false and, if a learner picks it, worth flagging — Python 3 is close to universally present on modern Linux distributions, but that's not even the argument being made here, since the check specifically needs structure, not merely "a language that's present." D is simply false — Bash calls external commands constantly; that's most of what shell scripts are for.

---

**2. Grading guidance**

A strong answer explains that an exit code is a stable, machine-checkable contract that doesn't depend on exact wording, while grepping printed text is fragile — it breaks the moment someone rewords a message, translates output, or adds a new line that happens to contain the word "fail" in an unrelated sentence. Treating the Python script's exit code like any other check's PASS/FAIL result is what lets the Bash script (and, later, a CI pipeline or onboarding automation) depend on the sub-check without needing to know or care that it happens to be implemented in a different language — the process boundary is the actual interface. A strong answer should name a concrete failure mode of text-grepping specifically (e.g., a message like "nvidia-smi found, driver has not failed a health check" would false-positive-match a naive `grep -q fail`).

Partial credit if the answer identifies "exit codes are more reliable" without explaining a concrete way text-grepping breaks.

---

**3. Answer: B**

The whole value of building simulate mode into the script itself, as a flag, is that the exact same code path (argument parsing, check structure, output format) runs whether a real GPU is present or not — a learner, a CI runner with no GPU hardware, and a production host with real hardware are all running the identical script, distinguished only by one flag. A separate mock in a test file tests the *test*, not the tool an operator will actually run in the field. A is irrelevant (simulate mode doesn't touch the real-hardware path's performance). C overstates it as a universal requirement rather than a deliberate design choice for testability. D is a real risk worth naming as a red flag if a learner picks it — simulate mode is for development- and CI-time testability, not a substitute for ever validating against real hardware before trusting the tool in production.

---

**4. Grading guidance**

This is a direct application of Part 3's "done well vs. done technically" framing. Two separate things are broken, and a strong answer names both: (1) the report itself is unusable under time pressure — an undifferentiated wall of text with no grouping and no summary line forces the reader to manually scan and tally every line to determine overall status, which is exactly the condition under which a real failure gets missed; and (2) the exit code is disconnected from reality — a script that always exits 0 cannot be trusted by anything automated (a CI gate, an onboarding pipeline) regardless of how good its internal checks are, because the one signal automation actually reads is wrong. The fix: group output by what's being checked, end with one summary line and one clear verdict (READY/NOT READY), and make the exit code match that verdict exactly (non-zero on any failure).

Partial credit if only one of the two problems (report readability vs. exit code correctness) is identified.

---

**5. Grading guidance**

Any concrete, well-reasoned check tied to Session 2.2 material earns full credit. Strong examples: checking that DNS resolution actually succeeds for a hostname the service depends on (catches a host onboarded into a network where internal DNS isn't configured correctly, which "the port is free" and "the package is installed" checks would never surface); checking that a specific outbound port isn't silently blocked by a firewall or security group before the service tries to reach an external dependency; or checking that the host can actually reach a load balancer's health-check endpoint it's about to be registered behind. The important part of the answer is naming the specific onboarding gap the new check catches that the existing six checks structurally cannot — "the host looks locally healthy but can't actually talk to what it needs to talk to" is the throughline across any acceptable answer.

Partial credit if the proposed check is real but the explanation of the gap it catches is vague or restates an existing check.

---

**6. Grading guidance**

A strong answer concedes the technically-true part of the teammate's claim (yes, `subprocess.run` can call `ss`, `df`, and `command -v`, so Python *can* do all of it) while defending the actual reason to keep OS-level checks in Bash: these checks are, at their core, "run one command and interpret its exit code or a line of its output" — exactly what Bash's native command-substitution and exit-code idioms are built for, with no ceremony. Reimplementing them in Python means wrapping every one of them in `subprocess.run(..., capture_output=True)` boilerplate to do a job Bash does in one line, which is added complexity with no real benefit, and it also means the Python component now needs to safely execute arbitrary shell commands — a broader trust surface than the narrower, well-defined GPU-check job it's actually suited for. Where the teammate has a fair point: if the OS-level checks needed richer logic later (say, cross-referencing multiple package managers with structured version comparisons, or building a more complex report object), migrating that specific piece to Python would be defensible — the boundary isn't sacred, it's a judgment call re-made as the checks' actual complexity changes.

Full credit requires both halves: the defense of Bash for the current checks, and an honest concession of when the teammate's argument would start to win.
