# Session 2.4: Python for Ops

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 2.3 covered Bash patterns that don't quietly break in production —
`set -euo pipefail`, quoting discipline, trapping errors. That session earned
Bash a real place in your toolbox: for chaining commands, moving files
around, gluing together three other CLI tools, and running something on a
schedule, Bash is still the fastest thing to reach for on almost any Linux
box, because it's already there and it's built for exactly that job.

This chapter is about the moment Bash stops being the right tool. Every
operations engineer eventually writes a script that starts as fifteen lines
of Bash and, six months later, is four hundred lines of nested `if` blocks,
string-parsed JSON, and a comment reading `# TODO: this is fragile`. That
script needed to be Python from line one. This chapter covers why, and then
builds a real, working operational CLI tool — not a toy — using nothing but
the Python standard library: `argparse` for a real command-line interface,
disciplined error handling that produces messages an on-call engineer can
actually act on, and `subprocess` used safely instead of the shortcut that
quietly opens a security hole. By the end, you'll have a disk-usage checker
you could actually run against a real fleet of servers tomorrow.

---

## Part 1: Why Python Earns a Seat Next to Bash

### What Bash is genuinely good at

Bash's entire design center is: run a program, connect its output to another
program's input, check its exit code, repeat. For that job — orchestrating
other tools — nothing beats it for speed of writing or ubiquity of
availability. `for f in *.log; do gzip "$f"; done` is not a inferior Python
program; it's simply the right tool, already correctly used.

### Where Bash quietly stops being the right tool

Bash was never designed to be a general-purpose programming language, and it
shows the moment a script needs any of the following: a data structure more
complex than an array of strings, error handling with real granularity (not
just "did the last command exit non-zero"), or logic with more than two or
three branches.

**A concrete "this should have been Python, not Bash" example.** Picture a
script that reads a JSON file of service definitions (name, port, health
endpoint), checks each service's `/health` endpoint, and produces a summary:
how many are healthy, which ones failed, and why. In Bash, this typically
turns into `jq` calls piped through `grep` and `awk`, results captured into
string variables, "arrays" that are really just space-joined strings hoping
none of your service names ever contain a space, and error handling that
amounts to checking `$?` after every single external call and hoping you
didn't forget one. It's not that this is *impossible* in Bash — plenty of
production systems run exactly this kind of script — it's that every one of
those decisions (string-as-array, `$?`-checking, `jq`+`grep`+`awk` chains for
what is genuinely just "parse this JSON and loop over it") is Bash *fighting
its own grain* to do something a general-purpose language does natively. The
same script in Python is `json.load()`, a `for` loop over a list of dicts, a
`try/except` around the network call, and a dict tracking pass/fail counts —
readable by someone who didn't write it, six months later, without
re-deriving what the `awk` pattern was matching.

<div class="what-is-marker" data-title="What is... the actual dividing line?"></div>

There's no line count or complexity score that cleanly separates "still
Bash" from "should be Python" — but a useful gut check: if you're tracking
more than one or two pieces of related data per item (not just a list of
filenames, but a list of *records*, each with several fields), or your error
handling needs to distinguish between more than two failure modes, or you're
reaching for `jq`/`awk`/`sed` to parse structured data that has a real
schema, that's usually the point where Python's standard library — `json`,
`csv`, `dataclasses`, real `try/except` — will cost you less time than
fighting Bash's string-and-array model. Readability compounds, too: Python's
significant whitespace and named functions make a script's structure visible
at a glance in a way that a wall of piped shell commands doesn't.

### Core path vs. Pro path in this chapter

The Core-path skill in this chapter is: read a well-structured `argparse`
script, and write one from scratch for a task you understand. The Pro-path
extension — which this session's project builds — is: design that same tool
so it survives being handed to a team, not just run by the person who wrote
it. That means moving hardcoded thresholds and paths out of the script and
into a config file, and adding logging with a verbosity an on-call engineer
can dial up mid-incident without redeploying the tool.

---

## Part 2: Building a Real CLI with `argparse`

### The stdlib case, honestly made

Third-party libraries like **Click** and **Typer** are genuinely nicer to
write than `argparse` — decorator-based, less boilerplate, better defaults
for common patterns. If you're starting a new internal CLI tool from
scratch and can add a dependency, it's worth evaluating them. But
`argparse` is in the Python standard library on every Python 3 installation,
with no `pip install` and no dependency to pin, audit, or have break on you
during an incident. For an operational script that might get copied onto a
bare server with no internet access to `pip install` anything, that
"always available" property is worth knowing `argparse` cold, even if you
reach for `click` on a bigger, longer-lived project.

### Positional args, optional flags, and help text — a real example

`argparse` distinguishes between **positional arguments** (required,
identified by position, no `--` prefix) and **optional arguments** (flags,
identified by name, usually with a default). Here's a minimal but real
tool that checks whether a list of paths exist and reports their disk usage:

```python
import argparse

parser = argparse.ArgumentParser(
    prog="diskcheck",
    description="Check disk usage across one or more paths.",
)
parser.add_argument(
    "paths",
    nargs="+",
    help="One or more filesystem paths to check (e.g. / /var /home).",
)
parser.add_argument(
    "-t", "--threshold",
    type=int,
    default=90,
    help="Usage percentage (0-100) at which to flag a path. Default: 90.",
)
parser.add_argument(
    "-v", "--verbose",
    action="store_true",
    help="Print per-path details even when nothing is over threshold.",
)

args = parser.parse_args()
```

A few things worth being precise about, because `argparse`'s behavior here
is exact, not approximate:

- **`paths`** is positional — no `--` prefix, and `nargs="+"` means "one or
  more values, collected into a list," so `diskcheck / /var /home` gives
  `args.paths == ["/", "/var", "/home"]`. Omit it entirely and `argparse`
  exits with status 2 and prints a usage error to stderr automatically —
  you get that validation for free.
- **`--threshold`** is optional with a typed default. `type=int` means
  `argparse` converts the string from the command line and raises its own
  clean error (again, exit code 2, message to stderr) if someone passes
  `--threshold abc`. You never have to write that validation yourself.
- **`--verbose`** with `action="store_true"` is the standard pattern for a
  boolean flag: present means `True`, absent means `False`, no value needed.
- **Help text is not optional polish.** Every `add_argument` call above
  includes a `help=` string, and `argparse` builds `--help`/`-h` output from
  them automatically, with zero extra code. Run `diskcheck --help` and you
  get a formatted usage summary for free — the same investment that helps a
  teammate six months from now who's never seen this script.

This is the actual, current behavior of `argparse` in Python 3 — not an
approximation. `-h`/`--help` is added automatically to every parser unless
you explicitly disable it, argument abbreviation (`--thresh` matching
`--threshold` if unambiguous) works by default, and `parser.parse_args()`
with no arguments reads from `sys.argv[1:]` automatically.

---

## Part 3: Error Handling That Doesn't Hand Someone a Stack Trace at 3 A.M.

### The actual failure mode this section fixes

An unhandled Python exception prints a full traceback to stderr and exits
with status 1. That's correct behavior for a script you're personally
debugging in your editor. It's a bad experience for an on-call engineer who
gets paged because a monitoring job's exit code went non-zero, opens the
log, and is handed forty lines of internal call-stack frames instead of one
sentence telling them what actually went wrong and what to do about it.

### try/except that produces an actionable message

The fix isn't "never let exceptions happen" — it's catching the exceptions
you can reasonably anticipate, at the point where you have enough context to
say something useful, and translating them into a short, specific message:

```python
import sys

def check_path(path):
    try:
        usage = shutil.disk_usage(path)
    except FileNotFoundError:
        print(f"ERROR: path does not exist: {path}", file=sys.stderr)
        return None
    except PermissionError:
        print(f"ERROR: permission denied reading: {path}", file=sys.stderr)
        return None
    return usage
```

Two details worth being deliberate about:

- **Catch specific exception types, not bare `except:`.** `FileNotFoundError`
  and `PermissionError` are both subclasses of `OSError`, and `shutil.
  disk_usage` genuinely raises exactly these for exactly these situations —
  a nonexistent path, or one you lack permission to stat. A bare `except:`
  (or even `except Exception:`) would also swallow a `KeyboardInterrupt`-
  style situation or a genuine bug elsewhere in the function, hiding
  problems you'd actually want surfaced.
- **Write the message for the reader, not for yourself.** "permission denied
  reading: /var/log/secure" tells an on-call engineer exactly what to check
  next (their user's read permissions on that path). A raw
  `PermissionError: [Errno 13] Permission denied: '/var/log/secure'`
  traceback tells them the same fact, buried under twenty lines of stack
  frames they have to read past first.

### Exit codes are part of the interface, not an afterthought

`sys.exit(n)` sets the process's exit code — the number every shell,
monitoring system, and CI pipeline checks to decide "did this succeed."
`sys.exit()` with no argument, or `sys.exit(0)`, means success; any nonzero
integer means failure, and by convention different nonzero codes can mean
*different kinds* of failure, which lets a caller (a cron job, a Kubernetes
liveness probe, a monitoring system) branch on more than just "it broke":

```python
EXIT_OK = 0
EXIT_THRESHOLD_EXCEEDED = 1
EXIT_INVALID_ARGS = 2
EXIT_PATH_ERROR = 3
```

A monitoring system alerting on this script can distinguish "a disk is
actually full" (1 — page someone) from "this script was misconfigured with
a bad path" (3 — file a ticket, don't page anyone) — a distinction a single
generic nonzero exit code can't express at all.

### stderr vs. stdout: not a stylistic choice

This is a real, load-bearing Unix convention, not decoration: **stdout is
for a program's actual output** — the data another program or a human
consuming this tool's output cares about — **and stderr is for diagnostics**
— errors, warnings, progress messages, anything about *how the program is
running* rather than *what it produced*. The practical reason this matters:
`diskcheck / /var --threshold 80 > results.txt` should capture only the
real results in `results.txt`, with error and warning messages still visible
on the terminal, not silently swallowed into the same file mixed in with
data a downstream script might try to parse. Python's `print(msg,
file=sys.stderr)` (as used above) and the standard library's `logging`
module (which writes to stderr by default) both respect this convention;
mixing diagnostics into stdout is one of the most common ways an
operational script quietly breaks the moment someone tries to pipe its
output somewhere.

---

## Part 4: `subprocess` — Calling Out to Shell Commands Safely

### Why this section exists: a real security discussion, not a style nitpick

Sometimes a Python ops script genuinely needs to run another program —
`systemctl status some-service`, `docker ps`, `du -sh /some/path`. Python's
`subprocess` module is the standard way to do that, and it has two very
different calling conventions with very different safety properties.

**The dangerous pattern:**

```python
import subprocess
path = get_path_from_somewhere()  # e.g. a CLI arg, a config value, user input
subprocess.run(f"du -sh {path}", shell=True)
```

**The safe pattern:**

```python
import subprocess
path = get_path_from_somewhere()
result = subprocess.run(["du", "-sh", path], capture_output=True, text=True)
```

The difference is not stylistic. `shell=True` hands your entire command
string to `/bin/sh` for interpretation — which means shell metacharacters
inside that string (`;`, `|`, `&&`, backticks, `$(...)`) are *interpreted by
the shell*, not treated as literal text. If `path` ever comes from anything
outside your own hardcoded source — a CLI argument, a config file another
team edits, a value pulled from an API — and it contains `/tmp; rm -rf /`,
the `shell=True` version doesn't run `du -sh` on a weirdly named directory;
it runs `du -sh /tmp` **and then separately runs `rm -rf /`**, because the
shell sees a command separator, not a directory name. This is a real,
well-documented class of vulnerability — OS command injection — and it's
exactly as dangerous in an internal ops script as in a public-facing web
app, because ops scripts routinely run with elevated privileges (`sudo`,
root cron jobs, service accounts with broad permissions) precisely because
they need to inspect or manage the whole system.

The safe pattern — passing a **list** of the program name and its arguments
— never invokes a shell at all. `subprocess.run(["du", "-sh", path])` runs
the `du` binary directly with `path` as a single, literal argument, no
matter what characters it contains. There is no shell to interpret `;` or
`|` as anything other than literal characters inside that one argument
string. This is the default, recommended way to call `subprocess.run` for
exactly this reason, and it should be your default even when you're
confident the input is "safe today" — inputs that start out hardcoded have
a way of becoming configurable, and the moment they do, a `shell=True` call
is one config change away from a vulnerability.

`capture_output=True, text=True` captures the subprocess's stdout/stderr as
Python strings (rather than letting them print directly to the terminal or
raw bytes) so your script can inspect `result.stdout`, check
`result.returncode`, and decide what to do next — the same pattern the
worked example below uses.

---

## A Worked Example: A Real Disk-Usage Checker

Here's the complete tool this chapter has been building toward — genuinely
useful, not a toy. It checks disk usage across a list of paths using only
the standard library, and exits non-zero with a specific, actionable message
if any path exceeds a threshold — exactly the kind of check a cron job or a
monitoring system would run every few minutes across a fleet.

```python
#!/usr/bin/env python3
"""diskcheck.py -- check disk usage across one or more paths, exit non-zero
if any path is at or above a usage threshold."""

import argparse
import shutil
import sys

EXIT_OK = 0
EXIT_THRESHOLD_EXCEEDED = 1
EXIT_PATH_ERROR = 3


def check_path(path, threshold):
    """Return (percent_used, over_threshold) for `path`, or None on error."""
    try:
        usage = shutil.disk_usage(path)
    except FileNotFoundError:
        print(f"ERROR: path does not exist: {path}", file=sys.stderr)
        return None
    except PermissionError:
        print(f"ERROR: permission denied reading: {path}", file=sys.stderr)
        return None

    percent_used = (usage.used / usage.total) * 100
    return percent_used, percent_used >= threshold


def main():
    parser = argparse.ArgumentParser(
        prog="diskcheck",
        description="Check disk usage across one or more paths.",
    )
    parser.add_argument("paths", nargs="+", help="Paths to check.")
    parser.add_argument("-t", "--threshold", type=float, default=90.0,
                         help="Usage percent to flag at. Default: 90.")
    parser.add_argument("-v", "--verbose", action="store_true",
                         help="Print every path, not just flagged ones.")
    args = parser.parse_args()

    any_error = False
    any_over = False

    for path in args.paths:
        result = check_path(path, args.threshold)
        if result is None:
            any_error = True
            continue

        percent_used, is_over = result
        if is_over:
            any_over = True
            print(f"CRITICAL: {path} is {percent_used:.1f}% full "
                  f"(threshold: {args.threshold}%)")
        elif args.verbose:
            print(f"OK: {path} is {percent_used:.1f}% full")

    if any_error:
        sys.exit(EXIT_PATH_ERROR)
    if any_over:
        sys.exit(EXIT_THRESHOLD_EXCEEDED)
    print(f"OK: all {len(args.paths)} path(s) under {args.threshold}% threshold.")
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()
```

Run `python diskcheck.py / /var --threshold 50` and it prints a clean,
one-line-per-flagged-path summary and exits 1 if anything's over 50%
full — exactly the contract a cron job or CI health check needs: something
it can run unattended, whose exit code alone tells it whether to page
someone, and whose stdout is clean enough to also pipe into a log file or a
Slack-notification script without extra parsing. This session's exercise
extends this exact pattern to log files instead of disks; this session's
project takes this exact script and gives it a config file and real
logging, so it survives being handed to a team instead of just the person
who wrote it.

---

## Points to Remember

- **Bash is genuinely the right tool for orchestrating other commands** —
  Python earns its place once a script needs real data structures, granular
  error handling, or logic with more than two or three branches; a JSON-
  parsing, multi-condition health-check script is a textbook "should have
  been Python" case.
- **`argparse` is worth knowing cold** even though `click`/`typer` are nicer
  to write, because it's in the standard library on every Python 3
  install — no dependency to pin or have break during an incident.
  Positional args (`nargs="+"`) are required and identified by position;
  optional flags (`-t`/`--threshold`) have defaults and are identified by
  name; `--help` output is generated automatically from your `help=`
  strings at no extra cost.
- **Catch specific exceptions** (`FileNotFoundError`, `PermissionError`),
  not bare `except:`, and translate them into short, specific messages an
  on-call engineer can act on instead of a raw traceback.
- **`sys.exit(n)` is part of your script's interface**, not an
  afterthought — different nonzero codes let a caller (cron, a monitoring
  system, CI) distinguish different failure categories, not just "it
  broke."
- **stdout is for output, stderr is for diagnostics** — a real Unix
  convention, not a style preference; mixing the two is one of the most
  common ways an operational script breaks the moment someone pipes its
  output somewhere.
- **`subprocess.run([...])` with a list of arguments never invokes a shell**
  and is immune to command injection; `subprocess.run(f"...", shell=True)`
  hands your whole string to `/bin/sh`, where shell metacharacters (`;`,
  `|`, `&&`) in any untrusted input become executable commands, not literal
  text — a real, well-documented vulnerability class, not a nitpick.
- **The Core/Pro framing applies here too:** Core is writing a correct,
  well-structured single-purpose CLI tool; Pro is designing that same tool
  so it survives being handed to a team — externalized config instead of
  hardcoded thresholds, and logging with a verbosity an on-call engineer can
  dial up without redeploying anything.

---

## Quick Check: Fill in the Blanks

1. `argparse` arguments declared without a `--` prefix and collected by
   position (like `nargs="+"` paths) are called __________ arguments.
2. Catching `FileNotFoundError` and `PermissionError` specifically, instead
   of a bare `except:`, ensures you don't accidentally swallow __________
   you'd actually want surfaced.
3. `sys.exit(n)` with a nonzero `n` signals __________ to whatever process
   (a shell, a cron job, CI) checks this script's exit status.
4. By Unix convention, a program's actual output belongs on __________,
   while diagnostics, warnings, and errors belong on stderr.
5. Passing a __________ of arguments to `subprocess.run` (instead of a
   single string with `shell=True`) avoids invoking a shell entirely, which
   prevents command injection.

**Answers:** 1. positional — 2. exceptions/bugs — 3. failure — 4. stdout —
5. list

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.4-quiz.md`](../../assessments/quizzes/week-02/session-2.4-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.4-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"When would you reach for Python over Bash for an operational script, and when is Bash still the right call?"*
2. *"Walk me through the difference between `subprocess.run(["cmd", arg])` and `subprocess.run(f"cmd {arg}", shell=True)` — why does that difference matter?"*
3. *"How do you design error handling in an operational script so an on-call engineer at 3 a.m. isn't decoding a raw stack trace?"*
4. *"What's the difference between a positional argument and an optional flag in `argparse`, and when would you choose one over the other for a given tool?"*
5. *"Why does stdout vs. stderr matter for a script that might get piped into another tool or a monitoring system?"*

---

## Core path — guided activity

**Log-File Scanner CLI.** Building directly on this chapter's disk-usage
checker, you'll complete a starter CLI tool (`logscan.py`) that scans one or
more log files for lines at or above a given severity, using `argparse` for
its interface, specific exception handling for missing/unreadable files, and
meaningful exit codes if the error count crosses a threshold. Full
instructions: [`codebase/exercises/week-02/session-2.4/`](../../codebase/exercises/week-02/session-2.4/).

## Pro path — extended challenge

You'll take this chapter's own `diskcheck.py` and extend it so it doesn't
just take command-line arguments — it can load its paths and threshold from
a JSON config file instead, with CLI flags able to override individual
config values, plus real `logging`-module output with a `-v`/`-vv`
verbosity flag an on-call engineer can dial up without redeploying the
tool.

## What's next

Session 2.5 — **GPU & CUDA Environment Basics** — is where the "standard
Linux ops" half of this week hands off to what changes once GPUs enter the
picture: drivers, `nvidia-smi`, and CUDA toolkit versioning as their own
operational surface.
