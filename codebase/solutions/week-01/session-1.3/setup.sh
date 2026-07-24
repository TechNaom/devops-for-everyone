#!/usr/bin/env bash
# Builds trunk-demo/ from scratch, running the exact same git commands
# a learner runs by hand in the exercise -- safe to run repeatedly (it
# removes any previous trunk-demo/ next to this script first).
set -euo pipefail

cd "$(dirname "$0")"
rm -rf trunk-demo
mkdir trunk-demo && cd trunk-demo

git init -q -b main
git config user.email "you@example.com"
git config user.name "Your Name"
mkdir app

cat > app/report.py <<'EOF'
"""A tiny reporting module used to demo a trunk-based workflow."""


def generate_report(rows):
    """Return the report as a list of formatted lines."""
    lines = [f"Report: {len(rows)} rows"]
    for row in rows:
        lines.append(f"- {row}")
    return lines


def main():
    rows = ["alpha", "beta", "gamma"]
    for line in generate_report(rows):
        print(line)


if __name__ == "__main__":
    main()
EOF
git add app/report.py
git commit -q -m "Initial report generator"
echo "== Step 0 committed to main =="

git checkout -q -b add-csv-export-flag
cat > app/report.py <<'EOF'
"""A tiny reporting module used to demo a trunk-based workflow."""
import os


def csv_export_enabled():
    """Feature flag: CSV export is off by default everywhere until we
    deliberately turn it on."""
    return os.environ.get("FEATURE_CSV_EXPORT") == "1"


def generate_report(rows):
    """Return the report as a list of formatted lines."""
    lines = [f"Report: {len(rows)} rows"]
    for row in rows:
        lines.append(f"- {row}")
    if csv_export_enabled():
        lines.append("[csv export available]")
    return lines


def main():
    rows = ["alpha", "beta", "gamma"]
    for line in generate_report(rows):
        print(line)


if __name__ == "__main__":
    main()
EOF
git add app/report.py
git commit -q -m "Add csv_export_enabled feature flag (off by default)"
git checkout -q main
git merge --ff-only add-csv-export-flag -q
git branch -d add-csv-export-flag -q 2>/dev/null || git branch -d add-csv-export-flag
echo "== Step 1 merged to main (fast-forward) =="

git checkout -q -b csv-export-logic
cat > app/report.py <<'EOF'
"""A tiny reporting module used to demo a trunk-based workflow."""
import os


def csv_export_enabled():
    """Feature flag: CSV export is off by default everywhere until we
    deliberately turn it on."""
    return os.environ.get("FEATURE_CSV_EXPORT") == "1"


def generate_report(rows):
    """Return the report as a list of formatted lines."""
    lines = [f"Report: {len(rows)} rows"]
    for row in rows:
        lines.append(f"- {row}")
    if csv_export_enabled():
        lines.append(to_csv(rows))
    return lines


def to_csv(rows):
    """Format rows as a single CSV line -- the actual feature, merged to
    trunk while still hidden behind the flag."""
    return "csv: " + ",".join(rows)


def main():
    rows = ["alpha", "beta", "gamma"]
    for line in generate_report(rows):
        print(line)


if __name__ == "__main__":
    main()
EOF
git add app/report.py
git commit -q -m "Implement to_csv() behind csv_export_enabled flag"
git checkout -q main
git merge --ff-only csv-export-logic -q
git branch -d csv-export-logic -q 2>/dev/null || git branch -d csv-export-logic
echo "== Step 2 merged to main (fast-forward) =="

echo
echo "--- git log ---"
git log --oneline

echo
echo "--- flag off (default) ---"
python app/report.py || python3 app/report.py

echo
echo "--- flag on ---"
FEATURE_CSV_EXPORT=1 python app/report.py || FEATURE_CSV_EXPORT=1 python3 app/report.py
