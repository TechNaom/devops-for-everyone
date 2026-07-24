# Solution: Trunk-Based Workflow, Hands-On

**Session 1.3 — Version Control at Scale · Core path**

This is the fully worked-through version of the exercise, with every
`git` command documented in the order it was actually run (this exact
transcript was executed and verified while writing this session — every
command below runs as shown). Use it to check your own repository's
history and final files, or run [`setup.sh`](setup.sh) to generate the
whole thing in one shot.

---

## Option A — run the script

```bash
bash setup.sh
```

This builds a fresh `trunk-demo/` directory next to it, running every
step below for you, and prints the flag-off / flag-on output at the end.

## Option B — follow the transcript by hand

```bash
mkdir trunk-demo && cd trunk-demo
git init -b main
git config user.email "you@example.com"
git config user.name "Your Name"
mkdir app
```

Create `app/report.py` with the Step 0 content (see
[`final/report.py`](final/report.py) for the end state — the Step 0
starting point is the exercise's own `starter/report.py`), then:

```bash
git add app/report.py
git commit -m "Initial report generator"
```

```bash
git checkout -b add-csv-export-flag
```

Edit `app/report.py` to add `csv_export_enabled()` (env-var-gated) and a
placeholder line in `generate_report()`:

```bash
git add app/report.py
git commit -m "Add csv_export_enabled feature flag (off by default)"
git checkout main
git merge --ff-only add-csv-export-flag
git branch -d add-csv-export-flag
```

```bash
git checkout -b csv-export-logic
```

Edit `app/report.py` again: add `to_csv(rows)` and call it from
`generate_report()` in place of the placeholder, still behind the flag:

```bash
git add app/report.py
git commit -m "Implement to_csv() behind csv_export_enabled flag"
git checkout main
git merge --ff-only csv-export-logic
git branch -d csv-export-logic
```

Verify:

```bash
python app/report.py                       # flag off (default)
FEATURE_CSV_EXPORT=1 python app/report.py   # flag on
```

Expected `git log --oneline` at the end (newest first, no merge commits —
every merge was a fast-forward):

```
<hash>  Implement to_csv() behind csv_export_enabled flag
<hash>  Add csv_export_enabled feature flag (off by default)
<hash>  Initial report generator
```

---

## Reflection — model answers

**1. When was the feature "in production"?**
Technically, from the moment the Step 1 merge landed — `csv_export_enabled()`
was on trunk and trunk was deployable the whole time, even though the
real CSV logic didn't exist yet. Under GitFlow, the honest answer to "is
this in production" would have been "no" for the entire multi-day life of
the feature branch, then briefly ambiguous during release-branch
stabilization, then finally yes at release. Trunk-based development
collapses that ambiguity: the code's presence in production and the
feature's visibility to users are two separate, independently-controlled
things.

**2. What would break the fast-forward?**
If anyone else had committed to `main` after you branched
`add-csv-export-flag` but before you merged it back, `git merge --ff-only`
would fail (refusing to merge, rather than silently creating a merge
commit) — you'd need to rebase or merge normally, and now you're resolving
a conflict, however small. The shorter a branch lives, the smaller the
window for that to happen at all, which is precisely why trunk-based
teams treat "branch lifetime measured in hours, not weeks" as a real
discipline rather than a nicety — it's what keeps merges landing
consistently as fast-forwards instead of arbitrary case-by-case conflict
resolution.

**3. The operational cost of a leftover feature flag**
Every flag that stays in the codebase after its feature has fully shipped
is a permanent branch in the code's logic that has to be mentally tracked,
tested (in principle, both states), and reasoned about by anyone reading
`generate_report()` from then on — "stale flag accumulation" is a real,
named failure mode trunk-based teams have to actively manage. The fix:
once `csv_export_enabled()` is on for 100% of users and has been stable
for a reasonable bake-in period, a follow-up (small!) PR deletes the flag
check entirely and makes CSV export unconditional — flag removal is a
normal, expected last step of the feature's lifecycle, not optional
cleanup that's fine to skip.
