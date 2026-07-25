# Exercise: Debug the Broken Unit File

**Session 2.1 — The Linux Toolbox Every DevOps Engineer Actually Uses · Core path**

**Requirements:** a real Linux box or VM with systemd (Ubuntu, Debian, Fedora,
or similar — WSL2 with systemd enabled also works). This exercise genuinely
needs `sudo` and a live systemd — there's no meaningful way to simulate unit
file supervision behavior without it.

**Time:** ~20–25 minutes.

**Files:** `metrics-reporter.service` (the unit file — has one bug),
`app/metrics-reporter.sh` (the script it's supposed to run — this file is
correct, don't change it).

---

## The scenario

You've been handed a tiny internal "heartbeat" agent — `metrics-reporter.sh`
— that's supposed to run continuously as a systemd service, writing a
timestamped heartbeat line to `/var/log/metrics-reporter/metrics.log` every
5 seconds. Someone on the team wrote the unit file for it, followed the
"run it as a dedicated account, not root" advice from this session's lesson
— and it doesn't start. Your job is to find out exactly why, using the same
process the lesson's worked scenario walked through: check `systemctl
status`, read `journalctl`, then verify the permission/account model
directly instead of guessing.

## Step 0 — Install everything as given (don't fix anything yet)

```bash
# Create the dedicated service account (deliberately NOT matching the
# unit file's User= — pay attention to this step, it matters later):
sudo useradd --system --no-create-home --shell /usr/sbin/nologin metricsagent

# Install the script:
sudo mkdir -p /opt/metrics-reporter
sudo cp app/metrics-reporter.sh /opt/metrics-reporter/metrics-reporter.sh
sudo chmod +x /opt/metrics-reporter/metrics-reporter.sh

# Create the log directory, owned by the service account:
sudo mkdir -p /var/log/metrics-reporter
sudo chown metricsagent:metricsagent /var/log/metrics-reporter

# Install the (buggy) unit file:
sudo cp metrics-reporter.service /etc/systemd/system/metrics-reporter.service
sudo systemctl daemon-reload
```

## Task 1 — Try to start it, and observe what actually happens

```bash
sudo systemctl start metrics-reporter
sudo systemctl status metrics-reporter
```

You should see the unit end up in a `failed` state almost immediately.
Read the status output carefully — note the exit code it reports next to
`Main PID` or `code=exited`.

## Task 2 — Read the actual logs, don't guess from status alone

```bash
sudo journalctl -u metrics-reporter --since "5 min ago"
```

Look for the specific line systemd logs about *why* the process couldn't
even be started — this is a different failure mode than the "permission
denied reading a file" scenario from the lesson's worked example, even
though both ultimately trace back to the same category of problem (an
account/permission mismatch). Write down, in your own words, what the log
line is telling you.

## Task 3 — Confirm the root cause against the account model directly

```bash
id metricsagent
grep -E '^(User|Group)=' metrics-reporter.service
```

Compare what these two commands actually show you. That comparison is the
entire bug — once you see it side by side, the fix should be obvious.

## Task 4 — Fix it

Edit `metrics-reporter.service` so its `User=`/`Group=` directives match
the account that actually exists on the box (the one you created in Step
0), then:

```bash
sudo cp metrics-reporter.service /etc/systemd/system/metrics-reporter.service
sudo systemctl daemon-reload
sudo systemctl reset-failed metrics-reporter
sudo systemctl start metrics-reporter
sudo systemctl status metrics-reporter
```

`status` should now show `active (running)`. Confirm the heartbeat is
actually being written:

```bash
sudo tail -f /var/log/metrics-reporter/metrics.log
```

You should see a new `heartbeat ok` line appear roughly every 5 seconds.
Also confirm it's running as the account you expect:

```bash
ps -eo pid,user,cmd | grep metrics-reporter.sh
```

## Task 5 — Debug the Reasoning

Before you looked at `journalctl`, would `ls -l` on the log file or script
have told you anything useful about this specific bug? Explain why or why
not — and contrast that with the lesson's worked scenario (the TLS key
permission failure), where `ls -l` *was* the deciding piece of evidence.
What does that difference tell you about when a permissions check is the
right next step versus when it isn't?

## What "done" looks like

- You can state, precisely, what systemd's exit status/log line meant (not
  just "it was a permissions thing" — name the actual mechanism: systemd
  couldn't resolve the configured `User=`/`Group=` to a real account on the
  box).
- Your fixed unit file starts cleanly, stays `active (running)`, and is
  confirmed writing to the log file as the correct account.
- Your answer to Task 5 correctly distinguishes "the configured account
  doesn't exist at all" (nothing to `ls -l` — the process never even reaches
  the point of touching a file) from "the account exists but lacks
  permission on a specific file" (exactly what `ls -l` is for).

## Checking your work

There's no automated grader for a systemd exercise like this one — compare
your fixed unit file and your Task 5 answer against the reference solution
in [`codebase/solutions/week-02/session-2.1/`](../../../solutions/week-02/session-2.1/)
once you've made a genuine attempt.

## Pro path

If you want the harder version of this exercise — designing a systemd unit
from scratch for a deliberately flakier service, choosing a restart policy
and resource limits, and reasoning through the trade-offs — see this
session's project:
[`chapters/session-2-1-the-linux-toolbox-every-devops-engineer-actually-uses/project/`](../../../../chapters/session-2-1-the-linux-toolbox-every-devops-engineer-actually-uses/project/).
