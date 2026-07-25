# Solution: Find and Fix the Bugs

**Session 2.3 — Shell Scripting for Automation · Core path reference**

This is the fully hardened version of `provision-project.sh`, with every
fix labeled inline against the four bug categories from the exercise.
Your own wording and exact implementation may differ in small ways —
what matters is that each of the four categories below is actually
addressed, not patched around.

## The four fixes

1. **`set -euo pipefail`** — added right after the shebang. Without it,
   the naive script printed "Project provisioned" and exited `0` even
   when the source directory didn't exist and nothing was actually
   copied. With it, a failed `cp` or a missing precondition now stops the
   script immediately, with a non-zero exit code a caller can actually
   check.

2. **Quoting** — every variable expansion (`"$project_name"`,
   `"$source_dir"`, `"$project_dir"`, `"$tmp_stage"`) is quoted. The
   naive script, given a project name like `"internal tools"`, silently
   created two directories (`demo-projects/internal` and `tools`)
   instead of one, because the unquoted expansion underwent word
   splitting. Quoting eliminates that entirely.

3. **Idempotency** — two separate checks were added:
   - `mkdir -p` (or an explicit existence check) instead of a bare
     `mkdir`, so re-running against an existing project doesn't error
     out or, worse, get silently swallowed by a missing `set -e`.
   - `cp -rn` (no-clobber) instead of a blind `cp -r`, so a file a human
     has hand-edited since the last provisioning run survives a re-run
     instead of being silently overwritten.
   - `project.conf` is only rewritten if its content doesn't already
     match what the script would write — a true "check before you act."

4. **Cleanup on every exit path** — `tmp_stage` is now created with
   `mktemp -d` (so concurrent runs never collide on the same path) and
   torn down by a `cleanup()` function registered with `trap cleanup
   EXIT`. This runs whether the script finishes normally, exits early on
   a missing source directory, or is stopped partway through by `set -e`
   catching a failed command — the staging directory never survives the
   script under any exit path, instead of only on the success path the
   naive version assumed.

## Verifying the fixes actually work

```bash
chmod +x provision-project.sh
mkdir -p demo-projects

# Spaces in the project name now produce exactly one directory:
./provision-project.sh "internal tools" template
ls demo-projects   # -> "internal tools", not "internal" and "tools"

# A missing source directory now fails loudly, with a non-zero exit code:
./provision-project.sh some-project no-such-dir; echo "exit: $?"

# Re-running preserves a hand-made customization instead of clobbering it:
./provision-project.sh billing template
echo "a hand-made customization" >> demo-projects/billing/welcome.txt
./provision-project.sh billing template
cat demo-projects/billing/welcome.txt   # customization line is still there

# No leftover staging directories in /tmp after any of the above:
ls /tmp | grep provision-stage || echo "clean -- trap-based cleanup worked"
```

Every one of these was verified against a real Bash shell before this
solution was finalized, including the space-in-project-name case and the
partial-failure/leftover-tmp-directory case.
