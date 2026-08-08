#!/usr/bin/env python3
"""
Mock-Interview Self-Scorer -- Session 13.5, Mock Technical & System-Design
Interviews. Reference solution.

Takes `mock_answers.json` -- five written answers to mock-interview-style
questions -- and flags the same three gaps this chapter's Sub-topic 4
argues separate a strong answer from a merely correct (or generic) one:
no concrete number, no named trade-off, and no named failure mode.

Three INDEPENDENT checks:

  - MISSING NUMBER: an answer with no digit character anywhere. A
    strong answer cites a real threshold, percentage, or count --
    "80% threshold," "100% attribution" -- not just a qualitative claim.

  - MISSING TRADE-OFF LANGUAGE: an answer that never names what it chose
    INSTEAD of, i.e. contains none of TRADEOFF_KEYWORDS ("instead of",
    "rather than", "versus", "trade-off", "not just"). A strong answer
    names the alternative it rejected and why, not just the choice made.

  - MISSING FAILURE MODE: an answer that never names a concrete failure
    mode, i.e. contains none of FAILURE_KEYWORDS. A strong answer
    references what actually breaks and how, the way this program's
    worked incidents always did.

Run it:

    python answer_scorer.py mock_answers.json
"""

import json
import sys

TRADEOFF_KEYWORDS = ["instead of", "rather than", "versus", "trade-off", "not just"]

FAILURE_KEYWORDS = ["crash", "outage", "incident", "cascading", "oom", "injection", "breaks", "failure"]


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# TODO 1: find_missing_number
#
# `answers` is the list of dicts from mock_answers.json, e.g.:
#   {"id": "a1", "question_id": "q-autoscaling", "text": "..."}
#
# Flag an answer if its "text" contains NO digit characters at all.
#
# Return a list of the offending answer dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_number(answers):
    return [a for a in answers if not any(ch.isdigit() for ch in a["text"])]


# ---------------------------------------------------------------------------
# TODO 2: find_missing_tradeoff_language
#
# `answers` is the list of dicts from mock_answers.json.
#
# Flag an answer if its "text" (lowercased) contains NONE of the phrases
# in TRADEOFF_KEYWORDS.
#
# Return a list of the offending answer dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_tradeoff_language(answers):
    results = []
    for a in answers:
        text = a["text"].lower()
        if not any(phrase in text for phrase in TRADEOFF_KEYWORDS):
            results.append(a)
    return results


# ---------------------------------------------------------------------------
# TODO 3: find_missing_failure_mode
#
# `answers` is the list of dicts from mock_answers.json.
#
# Flag an answer if its "text" (lowercased) contains NONE of the phrases
# in FAILURE_KEYWORDS.
#
# Return a list of the offending answer dicts, unchanged, in original
# order.
# ---------------------------------------------------------------------------
def find_missing_failure_mode(answers):
    results = []
    for a in answers:
        text = a["text"].lower()
        if not any(phrase in text for phrase in FAILURE_KEYWORDS):
            results.append(a)
    return results


# ---------------------------------------------------------------------------
# TODO 4: score_answers
#
# Combine the three checks above into one report dict:
#   {
#     "missing_number": find_missing_number(answers),
#     "missing_tradeoff_language": find_missing_tradeoff_language(answers),
#     "missing_failure_mode": find_missing_failure_mode(answers),
#   }
#
# This function should be a thin combinator -- it should not
# re-implement any of the three checks itself.
# ---------------------------------------------------------------------------
def score_answers(answers):
    return {
        "missing_number": find_missing_number(answers),
        "missing_tradeoff_language": find_missing_tradeoff_language(answers),
        "missing_failure_mode": find_missing_failure_mode(answers),
    }


# ---------------------------------------------------------------------------
# Everything below this line is done for you -- no need to modify it.
# ---------------------------------------------------------------------------

def print_report(candidate, report):
    print(f"Mock-interview self-score: {candidate}")
    print()

    missing_number = report["missing_number"]
    print(f"Answers with no concrete number ({len(missing_number)}):")
    print("=" * 60)
    if not missing_number:
        print("  (none)")
    for a in missing_number:
        print(f"  [{a['id']}/{a['question_id']}] \"{a['text']}\"")

    print()
    missing_tradeoff = report["missing_tradeoff_language"]
    print(f"Answers with no named trade-off ({len(missing_tradeoff)}):")
    print("=" * 60)
    if not missing_tradeoff:
        print("  (none)")
    for a in missing_tradeoff:
        print(f"  [{a['id']}/{a['question_id']}] \"{a['text']}\"")

    print()
    missing_failure = report["missing_failure_mode"]
    print(f"Answers with no named failure mode ({len(missing_failure)}):")
    print("=" * 60)
    if not missing_failure:
        print("  (none)")
    for a in missing_failure:
        print(f"  [{a['id']}/{a['question_id']}] \"{a['text']}\"")

    print()
    total_gaps = len(missing_number) + len(missing_tradeoff) + len(missing_failure)
    print("Self-score verdict")
    print("=" * 60)
    print(f"Total flagged gaps (across all checks): {total_gaps}")
    print("(A gap here doesn't mean the answer is wrong -- it means it's still too generic to be a strong answer.)")


def main():
    if len(sys.argv) != 2:
        print("Usage: python answer_scorer.py <mock_answers.json>")
        return 1

    data = load_json(sys.argv[1])
    answers = data["answers"]

    report = score_answers(answers)
    print_report(data.get("candidate", "unknown"), report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
