# Exercise: Trunk-Based Workflow, Hands-On

**Session 1.3 — Version Control at Scale · Core path**

You'll build a tiny local Git repository from scratch and walk through a
real trunk-based workflow: short-lived branches, a feature flag gating
unfinished work, and small fast-forward merges straight to trunk. Every
command below is a real `git` command you run yourself — there's no
simulation here.

**Requirements:** Git and Python 3 installed (`git --version`, `python
--version`). Any terminal (Bash, Git Bash, PowerShell) works — the
commands below are plain `git` and `python`, no shell-specific syntax.

**Time:** ~20 minutes.

---

## The scenario

You're adding a CSV export feature to a small reporting script. Under
GitFlow, this would live on one feature branch until fully done. Under
trunk-based development, you'll instead land it in two small, independent
increments, each merged to trunk (here, `main`) within minutes of being
written, with the incomplete feature hidden behind a feature flag the
whole time.

---

## Step 0 — Set up the repository

```bash
mkdir trunk-demo && cd trunk-demo
git init -b main
git config user.email "you@example.com"
git config user.name "Your Name"
mkdir app
```

Copy [`starter/report.py`](starter/report.py) into `app/report.py`. It's a
tiny reporting module with no CSV export yet — this is your starting
trunk.

```bash
git add app/report.py
git commit -m "Initial report generator"
```

Run it once to confirm it works:

```bash
python app/report.py
```

You should see three report lines. This first commit *is* trunk right
now — there's nothing else to integrate with yet, so it goes straight to
`main`.

---

## Step 1 — A short-lived branch for the feature flag

Real trunk-based teams still use branches — just short-lived ones, for a
single small increment, merged back within a day (often the same day).

```bash
git checkout -b add-csv-export-flag
```

Edit `app/report.py`: add a `csv_export_enabled()` function that reads an
environment variable, and call it from `generate_report()` to append a
placeholder line — **without** actually building the CSV logic yet. (See
[`starter/report_step1.py`](starter/report_step1.py) if you want to check
your version against a reference before moving on.)

```python
def csv_export_enabled():
    return os.environ.get("FEATURE_CSV_EXPORT") == "1"
```

Commit this small, self-contained increment:

```bash
git add app/report.py
git commit -m "Add csv_export_enabled feature flag (off by default)"
```

Merge it straight back to trunk. Because trunk hasn't moved since you
branched, this is a clean fast-forward — no merge commit, no conflict
surface, because the branch only existed for one small change:

```bash
git checkout main
git merge --ff-only add-csv-export-flag
git branch -d add-csv-export-flag
```

Notice what just shipped: a feature flag function now lives on trunk, but
since it defaults to off and nothing user-visible checks it yet, trunk is
still exactly as safe to deploy as it was before.

---

## Step 2 — A second short-lived branch for the actual logic

```bash
git checkout -b csv-export-logic
```

Now add the real CSV-formatting function, and have it only run **behind**
the flag you already merged:

```python
def to_csv(rows):
    return "csv: " + ",".join(rows)
```

...and inside `generate_report()`, replace the placeholder line with a
call to `to_csv(rows)`, still gated on `csv_export_enabled()`. Reference:
[`starter/report_step2.py`](starter/report_step2.py).

```bash
git add app/report.py
git commit -m "Implement to_csv() behind csv_export_enabled flag"
git checkout main
git merge --ff-only csv-export-logic
git branch -d csv-export-logic
```

---

## Step 3 — Prove the flag actually works

Run the report with the flag off (the default — this is what production
traffic sees right now):

```bash
python app/report.py
```

Then run it with the flag on (what you, as the developer, would flip on
for internal testing first):

```bash
# macOS/Linux/Git Bash:
FEATURE_CSV_EXPORT=1 python app/report.py

# PowerShell:
$env:FEATURE_CSV_EXPORT="1"; python app/report.py
```

You should see an extra `csv: alpha,beta,gamma` line appear **only** in
the second run. The complete feature has been on trunk since Step 2 —
what changes between the two runs is a runtime switch, not which code is
deployed.

---

## Step 4 — Look at what you actually did

```bash
git log --oneline
```

You should see three commits, all on `main`, with **no merge commits** —
every merge was a fast-forward, because every branch lived for one small
change and merged before trunk moved underneath it. Compare that history
to what Part 4 of the lesson describes happening under GitFlow for the
same feature: a five-day-old feature branch, a half-day of conflict
resolution merging into `develop`, and a separate release-branch merge
weeks later. Here, the entire feature reached trunk in two small,
low-risk merges, and was already deployable (behind its flag) after the
very first one.

---

## Reflection (write a few sentences)

1. At which point in this exercise was the CSV export feature "in
   production" — and does that answer surprise you compared to how
   GitFlow would answer the same question?
2. What would have made Step 1's merge *not* a fast-forward? What does
   that tell you about why trunk-based teams care about branch lifetime?
3. Feature flags aren't free — name one operational cost of leaving
   `csv_export_enabled()` in the codebase indefinitely, and what a team
   should do about it once the feature has fully shipped.

---

## Checking your work

Compare your final `app/report.py` and your `git log` against
[`codebase/solutions/week-01/session-1.3/`](../../../solutions/week-01/session-1.3/),
which includes the fully worked-through version with every command
documented, plus the exact reference files.
