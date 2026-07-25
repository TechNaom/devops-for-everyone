# Session 2.3 Quiz — Answer Key

Reference: [`weeks/week-02-linux-networking-scripting/session-2.3-shell-scripting-for-automation.md`](../../../weeks/week-02-linux-networking-scripting/session-2.3-shell-scripting-for-automation.md)

---

**1. Answer: B — `-u`**

`-u` (`set -o nounset`) makes referencing an unset variable a fatal error instead of silently expanding to an empty string. `-e` catches failed *commands*, not unset variables; `-o pipefail` is about pipeline exit statuses; `-x` is a debugging/trace flag (prints each command before running it), not an error-handling flag at all.

---

**2. Model answer**

The pipeline reports exit status **0** (success), because without `pipefail`, a pipeline's exit status is the exit status of its *last* command only — here, `tee -a out.log`, which succeeds regardless of what `curl` did, since it happily accepts and appends zero bytes of input. This is misleading because the actual intent of the line was "fetch this URL and log the result," and the fetch silently failed while the script reports total success — a caller checking `$?` or a CI step gating on this command's exit code would have no way to know the health check never actually happened. `set -o pipefail` fixes this by making the pipeline's exit status reflect the right-most command that failed (here, `curl`), not just the last one in the chain.

---

**3. Model answer**

If `$BUILD_DIR` is unset and referenced unquoted (or even quoted, since quoting doesn't fix an unset variable — only `-u` does), Bash expands it to an empty string by default. The literal `/*` immediately after it in the command is untouched text, not part of the expansion, so `rm -rf $BUILD_DIR/*` collapses to `rm -rf /*`. Depending on the invoking user's permissions, this attempts to recursively delete everything directly under the root filesystem that user can reach. This is exactly the class of bug `set -u` exists to catch: with `-u` on, the very first reference to the unset `$BUILD_DIR` aborts the script immediately with an "unbound variable" error, before `rm -rf` ever executes.

Look for: the candidate should identify that the empty expansion combines with the surrounding literal text to form a dangerous path (`/*`), and name `-u`/`set -o nounset` specifically, not just "better error handling" in the abstract.

---

**4. Answer: B — It produces the same end state whether run once or multiple times with the same inputs**

Idempotency is about convergent end state across repeated runs, not about speed (A), the presence of `set -euo pipefail` (C, which helps with fail-fast behavior but doesn't by itself make a script idempotent — a script can fail fast and still not be safe to re-run), or refusing to write to disk (D, which would make most provisioning scripts useless).

---

**5. Model answer**

`trap cleanup EXIT` registers the `cleanup` function (or command) to run automatically whenever the script exits, for any reason — a normal fall-through to the end, an explicit `exit` call, or an early exit triggered by `set -e` catching a failed command partway through. This guarantees teardown logic runs on every exit path instead of only the "happy path" that reaches the last line of the script.

A concrete scenario: a script creates a temporary staging directory with `mktemp -d`, then fails partway through (a `cp` fails, a precondition check fails, disk fills up). Without a trap, the cleanup line at the bottom of the script — the `rm -rf` of that staging directory — is never reached, because `set -e` already exited the script. The staging directory is left behind permanently. Run the same failing scenario a hundred times (a flaky retry loop in CI, for instance) and you accumulate a hundred orphaned staging directories, silently filling up disk over time until a completely unrelated, harder-to-diagnose incident results. With `trap cleanup EXIT` in place, the staging directory is removed regardless of how or why the script exited.

---

**6. Model answer**

What's missing is idempotency in the *acting* steps, not the setup: `set -euo pipefail` and quoting protect against crashes and word-splitting bugs, but neither one makes a script safe to re-run against state a previous run (or a human) already touched. The script needs a **check-before-act** step for both mutations: before creating `$RELEASE_DIR`, check whether it already exists (or just use `mkdir -p`, which is inherently idempotent) instead of assuming a clean start; and before overwriting `config.env`, compare the new content against what's already on disk (e.g., `cmp -s` the new version against the existing file, or check a marker inside it) and only write if it actually differs — so a CI retry that has nothing new to apply doesn't blindly clobber a file a human intentionally patched since the last run. The general fix: nothing should be unconditionally overwritten just because the script reached that line; every mutating step should first ask "is this already in the state I want," and only act if the answer is no.
