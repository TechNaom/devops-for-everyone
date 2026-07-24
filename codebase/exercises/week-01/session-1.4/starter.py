"""
Exercise -- Session 1.4: The ML/AI Lifecycle vs. the Software Lifecycle

Drift Detector (Core-path exercise)

Goal: make "drift" concrete and measurable instead of an abstract idea. Given
a BASELINE dataset (what a system was evaluated against) and a CURRENT
dataset (a sample of what it's actually seeing in production now), compute a
basic drift signal from two angles -- average input length, and how often a
set of "new vocabulary" keywords shows up -- and flag when the combined
signal crosses a threshold.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python starter.py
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
# call, not a law of nature -- the project extension asks you to reason about
# how you'd tune it.
DRIFT_THRESHOLD = 0.3


def average_word_length(tickets):
    """TODO: return the average number of words per ticket in `tickets`.

    Hint: len(some_string.split()) gives you the word count of one ticket.
    Return 0.0 for an empty list -- don't divide by zero.
    """
    # TODO: implement this
    return None


def keyword_frequency(tickets, keywords):
    """TODO: return the fraction (0.0-1.0) of tickets that contain at least
    one of `keywords`, using a case-insensitive substring match.

    Hint: lowercase both the ticket text and the keywords before comparing.
    Return 0.0 for an empty list of tickets.
    """
    # TODO: implement this
    return None


def compute_drift_signal(baseline, current, keywords):
    """TODO: compare `baseline` against `current` on two angles and combine
    them into one dict:

    1. `length_shift` -- the relative change in average word length:
       abs(current_avg - baseline_avg) / baseline_avg
    2. `keyword_shift` -- the absolute change in keyword frequency:
       abs(current_freq - baseline_freq)
    3. `combined_signal` -- the average of the two shifts above.

    Return a dict with these keys (see solution.py for the exact shape):
    baseline_avg_length, current_avg_length, length_shift,
    baseline_keyword_frequency, current_keyword_frequency, keyword_shift,
    combined_signal
    """
    # TODO: implement this
    return None


def flag_drift(signal, threshold=DRIFT_THRESHOLD):
    """TODO: return True if signal['combined_signal'] is at or above
    `threshold`, else False."""
    # TODO: implement this
    return None


def main():
    signal = compute_drift_signal(BASELINE_TICKETS, CURRENT_TICKETS, DRIFT_KEYWORDS)

    if signal is None:
        print("compute_drift_signal() isn't implemented yet.")
        print("Fill in the TODOs in starter.py, then run this again.")
        return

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
