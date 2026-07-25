# Session 2.4 Quiz — Answer Key

---

**1.** **C** — the task involves structured records (each service has
multiple fields) and needs to distinguish more than two failure modes,
which fights Bash's string-and-array model but maps directly onto Python's
native data structures (dicts/lists from `json.load()`) and `try/except`.
(A is wrong — Bash *can* make HTTP requests via `curl`; B is a general
runtime-speed claim that isn't the actual reason and isn't reliably true
either; D is simply false.)

---

**2.** A **positional argument** is required and identified purely by its
position on the command line (no `--name` prefix) — used for the "main
subject" of the command, the input(s) the tool genuinely can't run without
(e.g. the paths to check). An **optional argument (flag)**, declared with a
`-x`/`--name` prefix, usually has a sensible default and modifies behavior
rather than supplying the core input the tool operates on (e.g.
`--threshold`, `--verbose`). The rule of thumb: if the tool is meaningless
without this value, make it positional; if there's a reasonable default and
most invocations won't need to change it, make it an optional flag.

---

**3.** **C** — `subprocess.run(["du", "-sh", path])`. Passing a list of
arguments never invokes a shell at all, so shell metacharacters inside
`path` (`;`, `|`, `&&`, backticks) are treated as literal characters in a
single argument, not interpreted as separate commands. A, B, and D all hand
a string to a shell (`shell=True` or `os.system`, which always uses a
shell), meaning any shell metacharacters in `path` get interpreted as shell
syntax rather than literal text — the exact command-injection vulnerability
this session covers.

---

**4.** A strong answer covers: `shell=True` (or `os.system`) hands the
entire command string to `/bin/sh` for interpretation, so shell
metacharacters embedded in untrusted input (`;`, `|`, `&&`, `$(...)`,
backticks) are executed as separate commands or substitutions, not treated
as literal text. Concretely, if `path` contains something like
`/tmp; rm -rf /`, the shell doesn't try to `du` a strangely-named directory
— it runs `du -sh /tmp` and then separately executes `rm -rf /`. This
matters even for "internal only" scripts because ops scripts routinely run
with elevated privileges (root cron jobs, `sudo`, broad-permission service
accounts) specifically because they need to inspect or manage the whole
system — exactly the context where a successful injection does maximum
damage. "Internal" also doesn't mean "fully trusted forever": inputs that
start out hardcoded often become configurable later (a path read from a
shared config file another team edits), and a `shell=True` call is then one
config change away from being exploitable.

---

**5.** The problem: the script let a raw, unhandled `PermissionError`
propagate all the way to a full traceback, instead of catching that
specific exception near the point where it has context (which path, what
operation) and printing one clear, actionable line — something like
`ERROR: permission denied reading: /var/log/secure` — that tells the
on-call engineer exactly what to check (their user's read permissions on
that path) without requiring them to parse twenty lines of stack frames
first. On exit codes: the script should use distinct nonzero codes for
distinct failure categories — e.g. 1 for "a disk is genuinely over
threshold" (an actual capacity problem, worth paging someone) versus a
different code, e.g. 3, for "this script hit a path/permissions error" (a
configuration or environment problem with the check itself, not a real
disk-capacity emergency). A monitoring system wired to page on exit code 1
but only file a ticket on exit code 3 avoids waking someone up at 3 a.m.
for what turned out to be a misconfigured monitoring user's permissions,
not an actual full disk.

---

**6.** stdout is, by Unix convention, reserved for a program's actual
output — the data a human or a downstream tool consuming this script cares
about. stderr is for diagnostics: errors, warnings, progress messages,
anything about *how the run went* rather than *what it produced*. If a
script mixes error/diagnostic text into stdout, a command like `diskcheck /
/var > results.txt` will capture that diagnostic noise mixed into
`results.txt` right alongside the real data, corrupting anything downstream
that tries to parse the file expecting only clean results (a script feeding
`results.txt` into a report generator, or a shell pipeline doing
`diskcheck ... | grep CRITICAL`, would now have to filter out diagnostic
lines it never expected to see there). Keeping diagnostics on stderr means
redirecting or piping stdout alone still gives a downstream consumer clean,
predictable data, while error/warning text remains visible on the terminal
regardless of where stdout was redirected.
