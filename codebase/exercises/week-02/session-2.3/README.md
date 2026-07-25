# Exercise: Find and Fix the Bugs

**Session 2.3 — Shell Scripting for Automation · Core path**

`provision-project.sh` sets up a new project workspace: it stages a copy
of a template directory, moves it into place under `demo-projects/`, and
writes a small `project.conf` and `setup.log`. It "works" the first time
you try it with a simple, single-word project name on a clean directory
— and that's exactly what makes it dangerous. It has four real,
intentional bugs, one from each category this session covers.

**Requirements:** Bash (Linux, macOS, WSL, or Git Bash on Windows all
work fine — no other tools needed).

**Time:** ~25–30 minutes.

---

## The task

Run the script a few different ways, observe what actually happens (not
just what it prints), and fix each bug you find. Don't just patch the
symptom — name which principle from the lesson each fix restores.

```bash
chmod +x provision-project.sh
mkdir -p demo-projects
./provision-project.sh billing template
cat demo-projects/billing/project.conf
```

That run probably looks fine. Now try these, and watch closely:

### Task 1 — Give it a project name with a space

```bash
./provision-project.sh "internal tools" template
```

Look at what actually landed under `demo-projects/` afterward (`ls
demo-projects`). Is there one directory, or more than one? Why?

### Task 2 — Point it at a source directory that doesn't exist

```bash
./provision-project.sh some-project no-such-directory
echo "exit code: $?"
```

Does the script report failure? Should it have?

### Task 3 — Run it twice against the same project

```bash
./provision-project.sh billing template
echo "a hand-made customization" >> demo-projects/billing/welcome.txt
./provision-project.sh billing template
cat demo-projects/billing/welcome.txt
cat demo-projects/billing/setup.log
```

What happened to the line you hand-added to `welcome.txt`? What happened
to `setup.log` across the two runs? Is either of those what you'd want
from a script meant to be safely re-run?

### Task 4 — Simulate a mid-run failure

Temporarily rename or hide the `template` directory partway through a
run (or just reason through the code): if `cp -r $TMP_STAGE/*
$PROJECT_DIR` were to fail after `mkdir $TMP_STAGE` already ran, would
`$TMP_STAGE` ever get cleaned up? Check `/tmp` for leftover
`provision-stage-*` directories after a few runs.

---

## Debug the Reasoning

Find and fix, in `provision-project.sh` itself, each of the following.
For each one, add a one-line comment above your fix naming which
principle from the lesson it restores:

1. **No `set -euo pipefail`.** The script has no fail-fast behavior at
   all — a failed `cp` or `mkdir` is printed and ignored, and the script
   still reports success (exit code `0`) and prints "provisioned"
   regardless of what actually happened.
2. **Unquoted variables.** Every `$PROJECT_NAME`, `$SOURCE_DIR`,
   `$PROJECT_DIR`, and `$TMP_STAGE` reference is unquoted, so a value
   with a space in it word-splits into multiple arguments.
3. **Not idempotent.** Re-running the script against an existing project
   silently overwrites any file a person has customized since the last
   run, and appends a duplicate line to `setup.log` every single time.
4. **No cleanup on failure.** `rm -rf $TMP_STAGE` only runs if every line
   above it succeeds — a partial failure leaves the staging directory on
   disk forever.

---

## Checking your work

There's no automated grader for this one — this is exactly the kind of
change you verify by re-running the failure scenarios above and
confirming they no longer misbehave. Once you've made a genuine attempt,
compare your fixed script against
[`codebase/solutions/week-02/session-2.3/provision-project.sh`](../../../solutions/week-02/session-2.3/provision-project.sh),
which documents each fix inline and includes a short write-up of why each
one matters.
