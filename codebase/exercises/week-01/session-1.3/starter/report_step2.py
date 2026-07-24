"""Reference for Step 2: the real CSV logic, still behind the flag --
this is what should be on trunk after your second short-lived branch
(csv-export-logic) merges.
"""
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
