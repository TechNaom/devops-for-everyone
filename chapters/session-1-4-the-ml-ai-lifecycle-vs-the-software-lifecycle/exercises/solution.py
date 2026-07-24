"""
Reference solution -- Session 1.4: The ML/AI Lifecycle vs. the Software Lifecycle

Drift Detector (Core-path exercise)

Makes "drift" concrete and measurable: given a BASELINE dataset (what a system
was evaluated against) and a CURRENT dataset (a sample of what it's actually
seeing in production now), compute a basic drift signal from two angles --
average input length, and how often a set of "new vocabulary" keywords shows
up -- and flag when the combined signal crosses a threshold.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py
"""

# --- Sample data -----------------------------------------------------------
# BASELINE_TICKETS: what the support-triage system was evaluated against.
# CURRENT_TICKETS: a sample of what it's actually receiving now, a few months
# later -- longer messages, and full of vocabulary ("tier", "subscription",
# "refund window") that didn't exist in the baseline at all, because the
# product changed underneath the system without a single line of its code
# changing.

BASELINE_TICKETS = [
    "My package has not arrived and the tracking number is not updating.",
    "I was charged twice for my last order please refund the extra charge.",
    "The shipping address on my order is wrong can you update it.",
    "My order is delayed and I need it by Friday for a gift.",
    "I received the wrong item in my package please send the correct one.",
    "Can you tell me when my order will ship out.",
    "The tracking link says delivered but I never received the package.",
    "I want to cancel my order before it ships.",
    "My invoice shows an incorrect billing amount please review it.",
    "I need to change my shipping address before the order ships.",
    "The package arrived damaged and I would like a replacement.",
    "I was billed for an item I never ordered.",
    "My refund has not shown up in my account yet.",
    "Can I combine two orders into one shipment to save on shipping.",
    "The estimated delivery date keeps changing on the tracking page.",
]

CURRENT_TICKETS = [
    "I upgraded to the new Pro tier last week but I am still being billed at the old rate and I would like this corrected as soon as possible.",
    "Since the subscription tiers changed I am not sure which plan I am on anymore and my invoice does not match what I signed up for.",
    "I was told the refund window changed from thirty days to fourteen days but nobody notified me before my return was rejected.",
    "The new subscription tier I signed up for does not seem to include the feature I was promised during the upgrade process.",
    "I tried to downgrade from the Pro tier back to the Basic tier and the site would not let me complete the change.",
    "My return was denied because of the new shorter refund window and I was never told the policy had changed.",
    "I signed up during the promotion for the new tier but I am being charged the regular subscription price instead.",
    "The refund window policy update is confusing and I want to know exactly how many days I have to return an item now.",
    "I am on the new annual subscription tier and I still see the bug where my dashboard shows the wrong renewal date.",
    "Ever since the subscription tiers launched I cannot find where to view my current plan details.",
    "The new refund window is too short and I missed it because the confirmation email never mentioned the change.",
    "I upgraded my subscription tier expecting more storage but the account still shows the old Basic tier limits.",
    "Can you explain the difference between the new subscription tiers because the pricing page is not clear at all.",
    "My return was rejected under the new refund window even though I contacted support within the old thirty day period.",
    "I am stuck on the legacy tier and support said I need to manually request the new subscription tier upgrade.",
]

# Vocabulary that shows up once a product change (new pricing tiers, a
# shortened refund window) starts appearing in real tickets -- this is the
# "new vocabulary" signal a drift detector watches for.
DRIFT_KEYWORDS = ["tier", "subscription", "refund window"]

# Combined signal at or above this value gets flagged. This is a judgment
# call, not a law of nature -- see the project for how you'd tune it.
DRIFT_THRESHOLD = 0.3


def average_word_length(tickets):
    """Average number of words per ticket in `tickets`."""
    if not tickets:
        return 0.0
    return sum(len(t.split()) for t in tickets) / len(tickets)


def keyword_frequency(tickets, keywords):
    """Fraction (0.0-1.0) of tickets containing at least one of `keywords`
    (case-insensitive substring match)."""
    if not tickets:
        return 0.0
    keywords_lower = [k.lower() for k in keywords]
    matches = 0
    for ticket in tickets:
        ticket_lower = ticket.lower()
        if any(keyword in ticket_lower for keyword in keywords_lower):
            matches += 1
    return matches / len(tickets)


def compute_drift_signal(baseline, current, keywords):
    """Compare `baseline` against `current` on two angles -- average ticket
    length, and keyword frequency -- and combine them into one signal.

    Each sub-signal is a *relative* or *proportional* shift so the two are on
    roughly comparable scales before being averaged together.
    """
    baseline_avg_length = average_word_length(baseline)
    current_avg_length = average_word_length(current)
    if baseline_avg_length:
        length_shift = abs(current_avg_length - baseline_avg_length) / baseline_avg_length
    else:
        length_shift = 0.0

    baseline_freq = keyword_frequency(baseline, keywords)
    current_freq = keyword_frequency(current, keywords)
    keyword_shift = abs(current_freq - baseline_freq)

    combined_signal = (length_shift + keyword_shift) / 2

    return {
        "baseline_avg_length": round(baseline_avg_length, 2),
        "current_avg_length": round(current_avg_length, 2),
        "length_shift": round(length_shift, 3),
        "baseline_keyword_frequency": round(baseline_freq, 3),
        "current_keyword_frequency": round(current_freq, 3),
        "keyword_shift": round(keyword_shift, 3),
        "combined_signal": round(combined_signal, 3),
    }


def flag_drift(signal, threshold=DRIFT_THRESHOLD):
    """True if the combined signal crosses `threshold`."""
    return signal["combined_signal"] >= threshold


def main():
    signal = compute_drift_signal(BASELINE_TICKETS, CURRENT_TICKETS, DRIFT_KEYWORDS)

    print("=== Drift Detector ===")
    print(f"Baseline tickets: {len(BASELINE_TICKETS)}   Current tickets: {len(CURRENT_TICKETS)}")
    print()
    print(f"Baseline avg ticket length: {signal['baseline_avg_length']} words")
    print(f"Current avg ticket length:  {signal['current_avg_length']} words")
    print(f"  -> length shift:          {signal['length_shift']:.1%}")
    print()
    print(f"Keywords watched: {DRIFT_KEYWORDS}")
    print(f"Baseline keyword frequency: {signal['baseline_keyword_frequency']:.1%}")
    print(f"Current keyword frequency:  {signal['current_keyword_frequency']:.1%}")
    print(f"  -> keyword shift:         {signal['keyword_shift']:.1%}")
    print()
    print(f"Combined drift signal: {signal['combined_signal']:.3f}   (threshold: {DRIFT_THRESHOLD})")

    if flag_drift(signal):
        print()
        print("DRIFT DETECTED: current tickets look meaningfully different from baseline.")
        print("-> In production, this should trigger a fresh evaluation against an")
        print("   updated golden dataset, not just a restart of the same service.")
    else:
        print()
        print("No significant drift detected -- current data still looks like baseline.")


if __name__ == "__main__":
    main()
