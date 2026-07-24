"""Reference for Step 1: the feature flag exists, but the CSV logic
doesn't yet -- this is what should be on trunk after your first
short-lived branch (add-csv-export-flag) merges.
"""
import os


def csv_export_enabled():
    """Feature flag: CSV export is off by default everywhere until we
    deliberately turn it on. Gating on an environment variable is the
    simplest possible version of a feature flag -- real systems usually
    use a flag service, but the principle (a runtime switch, not a
    version-control branch, decides what's visible) is identical."""
    return os.environ.get("FEATURE_CSV_EXPORT") == "1"


def generate_report(rows):
    """Return the report as a list of formatted lines."""
    lines = [f"Report: {len(rows)} rows"]
    for row in rows:
        lines.append(f"- {row}")
    if csv_export_enabled():
        lines.append("[csv export available]")  # placeholder -- Step 2 replaces this
    return lines


def main():
    rows = ["alpha", "beta", "gamma"]
    for line in generate_report(rows):
        print(line)


if __name__ == "__main__":
    main()
