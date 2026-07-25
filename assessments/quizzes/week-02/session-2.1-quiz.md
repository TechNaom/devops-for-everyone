# Session 2.1 Quiz: The Linux Toolbox Every DevOps Engineer Actually Uses

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** Which command gives you a live-updating, sorted-by-resource-usage view of every running process, and is typically your first move when someone reports "the box is slow"?

A. `journalctl -u <unit> -f`
B. `top` (or `htop`)
C. `systemctl list-units`
D. `apt list --installed`

---

**2. (Short answer)** A `ps aux` listing shows a process in state `Z`. What does that state actually mean, and why is a growing pile of them a real bug rather than a cosmetic detail?

---

**3. (Multiple choice)** A systemd unit file has a `[Service]` section with `Restart=on-failure` and `RestartSec=5`, but no `StartLimitIntervalSec=`/`StartLimitBurst=`. What is the most direct practical risk of leaving those two out?

A. The service will never restart automatically at all
B. `systemctl enable` will silently do nothing
C. A service stuck in a fast crash loop has no cap on restart attempts, and can hammer the host restarting indefinitely instead of systemd eventually giving up and marking it failed
D. The service will run as root instead of the configured `User=`

---

**4. (Scenario)** After a routine deploy, `systemctl status my-service` shows `Active: failed (Result: start-limit-hit)`, and `journalctl -u my-service` shows `Permission denied` opening a config file the service needs. `ls -l` on that config file shows it's owned `root:root` with mode `600`, and the unit file's `User=` is a dedicated non-root service account. Explain, specifically, what most likely happened during the deploy, and what the immediate fix is versus the systemic fix.

---

**5. (Short answer)** Explain, in your own words, what each section of a systemd unit file is actually for: `[Unit]`, `[Service]`, and `[Install]`. Specifically address what happens if a unit file has no `[Install]` section at all.

---

**6. (Scenario)** Your team is deciding whether to pin exact package versions (e.g., `nginx=1.24.0-2`) in production, or always install the latest available version. Walk through the trade-off on both sides, and describe the approach a mature organization typically lands on instead of either extreme.

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-02/session-2.1-quiz-answers.md`](../../answer-keys/week-02/session-2.1-quiz-answers.md)*
