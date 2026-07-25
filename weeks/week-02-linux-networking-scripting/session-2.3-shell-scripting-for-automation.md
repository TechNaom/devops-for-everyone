# Session 2.3: Shell Scripting for Automation

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Almost everyone who's touched a terminal has written a Bash script. Far fewer have written one that's actually safe to hand to a cron daemon, a CI runner, or a teammate who will run it at 3 a.m. without you in the room. That gap — between "a script that worked when I ran it" and "a script that can't quietly do the wrong thing when nobody's watching" — is the entire subject of this chapter.

The reason this gap matters so much more in automation than at an interactive prompt is simple: a human running commands by hand is a built-in error-correction layer. If `cp` prints an error, a person sees it and stops. If a variable is empty, a person notices the output looks wrong and investigates before doing anything destructive. An unattended script has none of that. It has only whatever discipline you built into it in advance. Every one of the patterns in this chapter exists to replace the judgment a human would have exercised in the moment with something the script itself checks for, every time, without fail.

This isn't a Bash syntax tutorial — this program assumes you can already write a loop and a conditional. It's about the small number of habits that separate a script that happens to work from one that's engineered not to break.

---

## Part 1: Why Discipline Matters More in Unattended Automation

### The disappearing safety net

When you run a command interactively, you are the safety net. You watch the output scroll past. You notice when `rm -rf` is about to touch more than you expected, because you can see the path on your screen before you hit Enter. You notice when a `cd` failed, because your prompt didn't change the way you expected. None of this is written down anywhere — it's tacit, in-the-moment judgment, and it's exactly why interactive shell use tolerates a level of sloppiness that would be dangerous in a script.

The moment that same sequence of commands gets saved into a `.sh` file and handed to a cron job, a CI pipeline step, a systemd timer, or a deployment tool, the safety net is gone. Nobody is watching the output in real time. Nobody is going to notice that `cd $DEPLOY_DIR` silently failed and the next ten commands just ran in the wrong directory instead. The script's behavior *is* the judgment now — whatever isn't explicitly checked for, isn't checked at all.

This is precisely the same theme this program keeps returning to since Session 1.1: a "wall of confusion" forms wherever a system's behavior depends on context that isn't actually present in the system. A shell script that assumes "the directory will exist" or "the variable will be set" or "this command won't fail" is making the exact same mistake as a team that assumes "ops will just know what normal looks like for this deploy" — it's substituting an assumption for a check. The fix, in both cases, is the same instinct: make the assumption an explicit, verified fact instead of a hope.

### What "production automation" actually demands

Concretely, a script meant to run unattended needs to do four things a quick interactive one-liner doesn't:

1. **Fail loudly and immediately** when something goes wrong, instead of plowing ahead with bad state.
2. **Treat missing input as an error**, not as an empty string that quietly propagates into every command that follows.
3. **Be safe to run more than once** — because retries, re-triggers, and re-runs after a partial failure are the normal case in automation, not an edge case.
4. **Clean up after itself**, on both success and failure, so a crashed run doesn't leave debris that corrupts the next run.

The rest of this chapter is those four ideas, made concrete.

---

## Part 2: `set -euo pipefail` — What Each Flag Actually Catches

Nearly every hardened Bash script starts with one line, right after the shebang:

```bash
#!/usr/bin/env bash
set -euo pipefail
```

It's tempting to treat this as a copy-pasted incantation. It's worth knowing exactly what each of the three pieces does, because each one catches a distinct, real category of bug.

### `-e` — exit immediately on a command failure

By default, Bash does not stop when a command fails. It prints whatever error the failed command produced (if any) and moves on to the next line, treating the exit code as just another piece of information nobody asked for. `set -e` changes that: the shell exits immediately the moment any command returns a non-zero exit status (with a handful of well-known exceptions — a command that's part of an `if`/`while` condition, or that appears before `&&`/`||`, is allowed to fail without ending the script, since its failure is presumably being handled deliberately).

**Before/after.** Take this fragment, deploying a build artifact:

```bash
cd /opt/releases/myapp
rm -rf ./*
cp -r /tmp/new-build/* .
```

If `cd /opt/releases/myapp` fails — the directory doesn't exist, a disk mount hasn't come up yet, a typo in the path — without `set -e`, the script does not stop. It stays in whatever directory it was already in and runs `rm -rf ./*` there. Depending on where that "wherever" happens to be, this ranges from harmless to catastrophic. With `set -e` in place, the failed `cd` ends the script on the spot, before `rm -rf` ever runs. That single flag turns "a directory that doesn't exist" from a data-destroying bug into a script that simply stops and reports failure.

### `-u` — treat unset variables as an error

By default, referencing a variable that was never set doesn't raise an error — it silently expands to an empty string. `set -u` (also written `set -o nounset`) makes that a fatal error instead: any attempt to expand an unset variable (with `$@`/`$*` as documented exceptions) causes the shell to print an error and exit.

**Before/after.** Consider a script meant to be invoked with an environment variable already exported by whatever system runs it:

```bash
echo "Deploying to $TARGET_ENV"
aws s3 sync ./build "s3://my-app-releases/$TARGET_ENV/"
```

If `TARGET_ENV` was never actually set — a typo in the CI job's environment configuration, a variable renamed in one place but not the other — without `set -u`, this script doesn't fail. It prints `Deploying to ` with nothing after it, and then happily syncs your build to `s3://my-app-releases//` — the double slash silently becoming a real, different S3 prefix, potentially overwriting or scattering files somewhere nobody intended. With `set -u` on, the very first reference to `$TARGET_ENV` aborts the script with `TARGET_ENV: unbound variable`, before a single file gets uploaded to the wrong place.

### `-o pipefail` — catch failures inside a pipeline

By default, a pipeline's exit status is the exit status of its *last* command only — if anything earlier in the pipe fails, that failure is invisible as long as the last stage succeeds. `set -o pipefail` changes that: the pipeline's exit status becomes the status of the right-most command that failed, or zero only if every stage of the pipe succeeded.

**Before/after.** Take a health-check step:

```bash
curl -sf https://internal-service/health | grep -q '"status":"ok"'
```

If `curl` fails outright — the service is down, DNS doesn't resolve, a TLS handshake fails — `curl -sf` exits non-zero and prints nothing. `grep -q` then receives empty input, finds no match, and also exits non-zero — so in this particular pipeline the failure happens to surface anyway. But swap in a pipeline where the last stage is more forgiving, like `| tail -1` or `| tee -a health.log`, and a failed `curl` becomes invisible: `tail` and `tee` will happily accept and pass along zero bytes of input and exit `0`, and the overall pipeline reports success even though nothing meaningful happened. `pipefail` closes exactly that gap — with it set, a failed `curl` anywhere upstream in the pipe makes the whole pipeline's exit status non-zero, regardless of what the last command does with the (empty) input it receives.

Put together, `set -euo pipefail` converts a script from "keeps running no matter what happens, and only the final command's fate is checked" into "stops the instant anything goes wrong, anywhere in the chain." That's the entire point: an unattended script's default behavior should be to fail fast and visibly, not to improvise past a problem it has no way to reason about.

---

## Part 3: Quoting Discipline

Even a script with `set -euo pipefail` at the top can silently do the wrong thing if it doesn't quote its variables — because unquoted expansion isn't primarily an error-handling problem, it's a problem of the shell reinterpreting a single value as multiple words.

### Why unquoted variables break

When Bash expands an unquoted `$variable`, the result goes through **word splitting** (breaking on whitespace, by default) and **filename expansion/globbing** (`*`, `?`, `[...]` get expanded against files on disk) before the command ever sees it. A value that was, semantically, one path or one string can silently turn into several separate arguments.

**Before/after.** Take a cleanup step operating on a directory path built from a variable:

```bash
mkdir $PROJECT_DIR
```

If `PROJECT_DIR` holds `/opt/projects/internal tools` (a perfectly ordinary directory name with a space in it — think "Internal Tools" as a project name typed by a human somewhere upstream), the unquoted expansion hands `mkdir` two separate arguments: `/opt/projects/internal` and `tools`. `mkdir` obligingly creates two directories — neither of which is the one directory the script actually meant to create. No error is raised; both `mkdir` calls succeed individually. Every later step that assumes `/opt/projects/internal tools` exists as a single directory will then fail against a path that was never actually created, and the person debugging it later has no reason to suspect that a *space in a name* is the root cause — the bug hides in a completely different symptom, several steps downstream.

Quoting the same line —

```bash
mkdir "$PROJECT_DIR"
```

— suppresses both word splitting and globbing on the expansion, so `mkdir` receives exactly one argument: the literal string held in `$PROJECT_DIR`, spaces and all. The rule of thumb worth internalizing: **quote every variable expansion unless you have a specific, deliberate reason not to** (the rare case being when you actually want word splitting, e.g. expanding an array of separate flags). Double quotes still allow variable and command substitution to happen (`"$HOME"`, `"$(date)"` both still expand); they only suppress the splitting and globbing that turns one value into several.

This isn't a hypothetical edge case reserved for oddly-named directories. It's the single most common way a script that was tested against `myapp` or `billing-service` breaks the first time it meets a real-world input with a space, an asterisk, or a value that happens to start with a dash — none of which are rare in the wild (Windows-style project names, human-entered form input, dates formatted with spaces).

---

## Part 4: Idempotency, Cleanup, and Meaningful Exit Codes

### Idempotency: safe to run twice

An **idempotent** script is one where running it a second time (or a tenth time) with the same inputs produces the same end state as running it once — it doesn't matter whether the previous run succeeded, failed halfway through, or was never attempted at all. This property matters enormously more in automation than in interactive use, because retries are the *normal* case for unattended systems: a cron job that failed due to a transient network blip will fire again on its own schedule; a CI step that timed out gets re-triggered by a human without them first auditing exactly how far the previous attempt got; a deployment tool that lost its connection mid-run gets pointed at the same target again.

The discipline that makes idempotency possible is simple to state and easy to skip under time pressure: **check before you act.** Don't unconditionally `mkdir` a directory — check whether it already exists, and only create it if it doesn't (or use `mkdir -p`, which is idempotent by construction). Don't unconditionally overwrite a config file — compare what you're about to write against what's already there, and only touch the file if it actually differs, so a config file a human has since hand-edited for a good reason isn't silently clobbered by a routine re-run. Don't assume "nothing exists yet" is the only starting state your script will ever see.

This connects directly back to Session 1.1's Third Way — Continual Learning, and specifically the instinct that a system should be *designed* not to punish an ordinary partial failure with a worse outcome. A script that assumes a clean starting state, run a second time after a first attempt died halfway through, doesn't just fail to finish the job — it can actively make things worse: doubling log entries, clobbering a file a later step already depended on, or erroring out on a `mkdir` that a well-designed script would have shrugged off. An idempotent script treats "this might be a re-run after a partial failure" as the default assumption, not a special case someone remembers to handle only after the first incident.

### Cleanup that runs no matter what: `trap ... EXIT`

Scripts routinely create temporary state — a scratch directory, a lock file, a staged file waiting to be moved into place. If the script fails partway through, that temporary state is normally left behind, because whatever cleanup line was written at the *bottom* of the script never gets reached — `set -e` (correctly) exited before execution got there.

Bash's `trap` command solves this directly: it registers a function or command to run when a specified signal (or shell event) occurs. `trap cleanup EXIT` runs the `cleanup` function when the script exits, **for any reason** — a normal fall-through to the end, an explicit `exit`, or an early exit triggered by `set -e` — which makes it the correct place to put teardown logic instead of duplicating it at every possible exit point.

```bash
tmp_stage=$(mktemp -d)

cleanup() {
  rm -rf -- "$tmp_stage"
}
trap cleanup EXIT

# ... do work using $tmp_stage ...
# if anything above fails, set -e triggers exit, and cleanup() still runs
```

Without the trap, a mid-script failure leaves `$tmp_stage` sitting on disk forever, growing into exactly the kind of disk-filling cruft that eventually causes a *second*, unrelated incident weeks later. With it, cleanup happens on every exit path, success or failure, without the author having to remember to duplicate the `rm -rf` at every `exit` statement in the script.

### Errors to stderr, and exit codes that mean something

Two smaller habits round this out. First: error messages belong on **stderr** (`>&2`), not stdout — so that a caller (a human, a CI system, a monitoring tool) can separate "this is the script's actual output" from "this is a message about something going wrong," and so that piping a script's real output elsewhere doesn't also silently swallow its errors.

```bash
if [[ ! -d "$source_dir" ]]; then
  echo "Error: source directory '$source_dir' does not exist." >&2
  exit 1
fi
```

Second: exit codes should be **meaningful and distinct**, not just "0 for whatever happened to work, 1 for everything else." A script that always exits `1` regardless of *why* it failed forces every caller to re-parse its printed text to figure out what actually went wrong. A script that reserves distinct, documented exit codes (say, `1` for bad usage/arguments, `2` for a missing precondition like an absent source directory, `3` for a failure partway through the actual work) lets an automated caller branch on *what kind* of failure occurred without ever reading a log message.

---

## A Worked Example: Hardening a Naive Provisioning Script

Here's a small, realistic script — the kind an engineer writes in five minutes to spin up a new project workspace on a shared server — with every bug this chapter has covered, followed by the fix for each one.

**The naive version:**

```bash
#!/bin/bash
PROJECT_NAME=$1
SOURCE_DIR=$2
PROJECT_DIR=/opt/projects/$PROJECT_NAME
TMP_STAGE=/tmp/provision-stage-$PROJECT_NAME

mkdir $TMP_STAGE
cp -r $SOURCE_DIR/* $TMP_STAGE

mkdir $PROJECT_DIR
cp -r $TMP_STAGE/* $PROJECT_DIR

echo "name=$PROJECT_NAME" > $PROJECT_DIR/project.conf
echo "provisioned by $(whoami)" >> $PROJECT_DIR/setup.log

rm -rf $TMP_STAGE
echo "Project $PROJECT_NAME provisioned at $PROJECT_DIR"
```

Run this once, against a clean server, with simple one-word inputs, and it looks like it works — that's exactly what makes it dangerous. Here's what actually happens under real conditions: with no `set -euo pipefail`, if `$SOURCE_DIR` doesn't exist, `cp -r $SOURCE_DIR/*` fails with an error printed to *stdout mixed in with everything else* — and the script keeps going regardless, still printing "Project provisioned" and exiting `0` at the end, even though nothing was actually copied. Give it a project name with a space in it (a real thing humans do, e.g. `"internal tools"`) and every unquoted `$PROJECT_DIR`/`$PROJECT_NAME` reference word-splits into multiple arguments, scattering directories and files across paths nobody intended. Run it a second time and `mkdir $PROJECT_DIR` fails because the directory already exists — again silently swallowed with no `set -e` — while the unconditional `cp -r` on top of it overwrites any file a human has since customized, and `setup.log` accumulates a duplicate line on every single re-run. And if the script dies partway (disk full, permission error mid-copy), `$TMP_STAGE` is left behind forever, since the cleanup line at the bottom is only ever reached on success.

**The hardened version, with each fix labeled:**

```bash
#!/usr/bin/env bash
set -euo pipefail                                    # Fix 1: fail fast, everywhere

readonly BASE_DIR="/opt/projects"

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <project-name> <source-template-dir>" >&2
  exit 1
fi

project_name=$1
source_dir=$2
project_dir="$BASE_DIR/$project_name"                # Fix 2: quoted throughout
tmp_stage=$(mktemp -d "/tmp/provision-stage-XXXXXX")  # Fix 4: unique + trap-managed

cleanup() {
  rm -rf -- "$tmp_stage"
}
trap cleanup EXIT                                     # Fix 4: cleanup on every exit path

if [[ ! -d "$source_dir" ]]; then                     # Fix 1: explicit precondition check
  echo "Error: source template directory '$source_dir' does not exist." >&2
  exit 1
fi

cp -r -- "$source_dir"/. "$tmp_stage"/                # Fix 2: quoted

if [[ -d "$project_dir" ]]; then
  echo "Project directory already exists -- re-run detected, syncing template only."
else
  mkdir -p -- "$project_dir"                          # Fix 3: idempotent creation
fi

cp -rn -- "$tmp_stage"/. "$project_dir"/              # Fix 3: no-clobber, preserves edits

conf_file="$project_dir/project.conf"
if [[ -f "$conf_file" ]] && grep -q "^name=$project_name\$" "$conf_file"; then
  echo "project.conf already correct -- leaving it untouched."   # Fix 3: check before writing
else
  echo "name=$project_name" > "$conf_file"
fi

echo "provisioned by $(whoami) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$project_dir/setup.log"
echo "Project '$project_name' provisioned at $project_dir"
```

Every fix maps directly back to a principle from this chapter: `set -euo pipefail` up top so a missing source directory or a failed copy stops the script instead of limping forward; every variable expansion quoted so a project name with a space produces one directory, not two; existence and content checks before every mutating step so a second run converges on the same state instead of clobbering it; and a `trap`-registered cleanup function so the staging directory disappears whether the script succeeds, fails on a bad precondition, or dies partway through the actual work. None of these fixes require exotic Bash features — the entire before/after difference is discipline, applied consistently, everywhere a naive script cuts a corner.

---

## Points to Remember

- **A human running commands interactively is a safety net an unattended script doesn't have** — every check a person would make in the moment (did that actually work? does this look right?) has to be written into the script explicitly, or it doesn't happen at all.
- **`set -euo pipefail`** should open nearly every production Bash script: `-e` exits on any command failure, `-u` turns unset-variable references into an immediate error instead of a silent empty string, and `-o pipefail` makes a pipeline's exit status reflect a failure anywhere in the pipe, not just its last stage.
- **Unquoted variable expansions undergo word splitting and globbing** — a single path with a space or a wildcard character can silently become multiple arguments to whatever command uses it. Quote every expansion by default.
- **Idempotency — check before you act** (does this directory exist, does this file already have the right content) — is what makes a script safe to re-run after a partial failure, which is the normal case in automation, not an edge case.
- **`trap cleanup EXIT`** guarantees teardown logic runs on every exit path — success, an explicit `exit`, or an early exit triggered by `set -e` — instead of only when the script reaches its last line.
- **Errors belong on stderr, and exit codes should be distinct and meaningful**, so an automated caller can tell what kind of failure happened without parsing log text.
- **The Core/Pro framing applies here too**: the Core path is writing one hardened script correctly; the Pro path is designing a script (or a family of them) that stays safe to re-run at scale, across teams, after any kind of partial failure — the subject of this session's project.

---

## Quick Check: Fill in the Blanks

1. The `-u` flag in `set -euo pipefail` causes the shell to treat a reference to an __________ variable as an immediate error.
2. Without `set -o pipefail`, a pipeline's exit status reflects only its __________ command, hiding failures earlier in the chain.
3. An unquoted variable expansion undergoes word splitting and __________ before the command receives it, which is why a value with a space can silently become multiple arguments.
4. A script that checks whether something already exists or already matches before acting on it is called __________ — safe to run more than once with the same result.
5. `trap cleanup __________` registers a function to run when the script exits, for any reason, including an early exit triggered by `set -e`.

**Answers:** 1. unset — 2. last — 3. globbing (filename expansion) — 4. idempotent — 5. EXIT

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.3-quiz.md`](../../assessments/quizzes/week-02/session-2.3-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.3-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"What exactly does each of `-e`, `-u`, and `-o pipefail` do, and can you give an example of a bug each one specifically would have caught?"*
2. *"Why does an unquoted variable expansion break on filenames or paths with spaces? Walk me through what the shell actually does with it."*
3. *"What does it mean for a shell script to be idempotent, and why does that matter more for a script run by cron or CI than for one you run by hand?"*
4. *"How does `trap ... EXIT` work, and why is it better than putting cleanup code at the bottom of the script?"*
5. *"You inherit a deployment script with no error handling that 'mostly works.' What's your first-pass checklist for hardening it before you trust it in production?"*

## Core path — guided activity

**Find and Fix the Bugs.** You'll be handed a naive project-provisioning script with the exact bug categories from this chapter — no `set -euo pipefail`, unquoted variables, no idempotency, no cleanup on failure — and asked to identify and fix each one, verifying your fixes actually work by running the script twice (including once with a project name that has a space in it). Full instructions: [`codebase/exercises/week-02/session-2.3/`](../../codebase/exercises/week-02/session-2.3/).

## Pro path — extended challenge

Write a more complex idempotent deployment-style script from scratch: one that provisions a directory structure for a service, writes its config file only if the content doesn't already match, and safely handles being re-run right after a simulated partial failure (a lock file left behind by a killed run) — applying trap-based cleanup and every principle from this session, not just copying the Core exercise's fixes.

## What's next

Session 2.4 — **Python for Ops** — moves from Bash to Python for the class of operational tooling that outgrows what a shell script can comfortably do: real data structures, error handling with actual exceptions, and CLIs meant to be maintained by more than one person.
