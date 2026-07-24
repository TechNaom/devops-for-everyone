"""A tiny reporting module used to demo a trunk-based workflow.

Step 0: this is the starting point -- no CSV export yet. Copy this into
app/report.py as your first commit on trunk (main).
"""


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
