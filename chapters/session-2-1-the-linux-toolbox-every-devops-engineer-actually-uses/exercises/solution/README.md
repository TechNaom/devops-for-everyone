# Debug the Broken Unit File — Reference Solution

> This is a reference response, not "the" answer for Task 5's written
> portion — your wording will and should differ. What matters is whether
> you correctly identified the exact mechanism of the bug, not just that
> "something about permissions was wrong."

---

## What was actually broken

The unit file shipped with:

```ini
[Service]
User=metrics-reporter
Group=metrics-reporter
```

But Step 0 of the exercise creates a system account named `metricsagent`,
not `metrics-reporter`. Nothing in the setup ever creates a Linux account
called `metrics-reporter` — it simply doesn't exist on the box. This is a
different, and in some ways more basic, failure than the lesson's worked
scenario: this isn't "the account exists but can't read a specific file,"
it's "systemd can't even resolve the configured account to start the
process at all."

## What `systemctl status` and `journalctl` actually show

```
$ sudo systemctl status metrics-reporter
● metrics-reporter.service - Tiny heartbeat / metrics reporter agent (exercise)
     Loaded: loaded (/etc/systemd/system/metrics-reporter.service; enabled)
     Active: failed (Result: exit-code) since ...
    Process: 6120 ExecStart=/opt/metrics-reporter/metrics-reporter.sh (code=exited, status=217/USER)

$ sudo journalctl -u metrics-reporter --since "5 min ago"
...  systemd[1]: Starting Tiny heartbeat / metrics reporter agent (exercise)...
...  systemd[6120]: metrics-reporter.service: Failed to determine user credentials: No such process
...  systemd[6120]: metrics-reporter.service: Failed at step USER spawning /opt/metrics-reporter/metrics-reporter.sh: No such process
...  systemd[1]: metrics-reporter.service: Main process exited, code=exited, status=217/USER
...  systemd[1]: metrics-reporter.service: Failed with result 'exit-code'.
```

`status=217/USER` is systemd's specific exit code for "the configured
`User=`/`Group=` could not be resolved to a real account" — this is
systemd itself failing before your script ever runs a single line, which
is why the log line comes from `systemd[6120]`, not from the script.
That's the single most important detail to notice: your script's own
`echo`/logging never has a chance to run, because the process was never
successfully spawned as any user at all.

## Confirming it directly (Task 3)

```
$ id metricsagent
uid=997(metricsagent) gid=997(metricsagent) groups=997(metricsagent)

$ grep -E '^(User|Group)=' metrics-reporter.service
User=metrics-reporter
Group=metrics-reporter
```

`id metricsagent` succeeds (the account exists); a hypothetical
`id metrics-reporter` would fail with `no such user` — that's the
side-by-side comparison the exercise asks for, and it's the entire bug in
two lines.

## The fix

Change both directives to the account that actually exists:

```ini
User=metricsagent
Group=metricsagent
```

Then:

```bash
sudo cp metrics-reporter.service /etc/systemd/system/metrics-reporter.service
sudo systemctl daemon-reload
sudo systemctl reset-failed metrics-reporter
sudo systemctl start metrics-reporter
sudo systemctl status metrics-reporter
```

`reset-failed` matters here for the same reason it mattered in the
lesson's worked scenario: once a unit accumulates enough failed start
attempts, systemd will refuse to try again until that failed state is
explicitly cleared, even after you've fixed the underlying cause.

After the fix, `ps -eo pid,user,cmd | grep metrics-reporter.sh` should show
the process running as `metricsagent`, and
`/var/log/metrics-reporter/metrics.log` should be receiving a new
`heartbeat ok` line roughly every 5 seconds.

## Task 5 — reference answer

`ls -l` would **not** have told you anything useful about this specific
bug, because the failure happens before the process ever touches a file.
`User=`/`Group=` resolution happens at the moment systemd tries to spawn
the process — it's asking "does this account exist on this system at
all," which is an entirely different question from "does this existing
account have permission on this specific file." There's no file to
inspect with `ls -l` yet, because the script was never actually executed.

Contrast that with the lesson's TLS-key scenario: there, the account
(`invoicesvc`) genuinely existed and the process genuinely started and ran
— it just failed the moment it tried to `open()` a specific file it didn't
have read access to. `ls -l` on that file, next to the unit's `User=`,
was exactly the right next step because the question was about a
*specific file's* permission bits versus a *specific, existing* account.

The general lesson: if `journalctl`/`systemctl status` reports something
about the process **failing to start at all** (exit codes in the
`2xx` range from systemd itself, like `217/USER` or `203/EXEC`), the bug
usually lives in the unit file's configuration (account, path,
permissions on the binary itself) rather than in the running
application's own behavior — check the unit file and the account/binary
first. If the process **does start** and then fails partway through doing
its actual work (an application-level log line, a stack trace, an
explicit "permission denied on this specific path" message from the
program itself), that's the point where checking file-level permissions
with `ls -l` against the account it's actually running as becomes the
right move — which is exactly the shape of the lesson's TLS-key scenario.
