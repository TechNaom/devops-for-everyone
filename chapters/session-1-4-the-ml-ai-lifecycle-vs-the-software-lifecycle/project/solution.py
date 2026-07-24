"""
Session 1.4 Project: Multi-Signal Weighted Drift Alert
See README.md in this folder for the full brief and an example run.

Pro-path build: the lesson's exercise tracked ONE keyword signal and ONE
length signal, averaged together. A real production drift monitor almost
always needs to watch SEVERAL signals at once, each of which matters by a
different amount -- and combine them into one weighted alert score instead of
eyeballing four separate numbers every morning.

No API key needed, no third-party libraries -- pure Python standard library.
Run: python solution.py
"""

# --- Sample data -------------------------------------------------------
# BASELINE_TICKETS: a calmer month of support tickets -- the traffic the
# triage system was evaluated against at launch.
# CURRENT_TICKETS: a later month's tickets, after a pricing/policy change
# shipped on the PRODUCT side (not the AI system's side). Some tickets now
# mention the new policy vocabulary, more of them carry frustrated language,
# and more of them are phrased as confused questions -- but not uniformly:
# this dataset is deliberately noisier and less extreme than the core
# exercise's, so the four signals genuinely disagree with each other, which
# is exactly why a single weighted score is more useful than four raw numbers.

BASELINE_TICKETS = [
    "My package has not arrived and the tracking number is not updating.",
    "I was charged twice for my last order please refund the extra charge.",
    "The shipping address on my order is wrong can you update it.",
    "My order is delayed and I need it by Friday for a gift.",
    "I received the wrong item in my package please send the correct one.",
    "Can you tell me when my order will ship out?",
    "The tracking link says delivered but I never received the package.",
    "I want to cancel my order before it ships.",
    "My invoice shows an incorrect billing amount please review it.",
    "I need to change my shipping address before the order ships.",
    "The package arrived damaged and I would like a replacement.",
    "I was billed for an item I never ordered.",
    "My refund has not shown up in my account yet.",
    "Can I combine two orders into one shipment to save on shipping?",
    "The estimated delivery date keeps changing on the tracking page.",
    "Do you offer expedited shipping for an extra fee?",
    "I would like to update the phone number on my account.",
    "The color I received does not match what was shown on the site.",
    "Please cancel my order, I found it cheaper elsewhere.",
    "My package shows delivered but it was left at the wrong address.",
]

CURRENT_TICKETS = [
    "I upgraded to the new Pro tier last week but I am still being billed at the old rate.",
    "My package has not arrived and the tracking number is not updating.",
    "This is unacceptable, my return was rejected under the new refund window and nobody told me it changed.",
    "Since the subscription tiers changed I am not sure which plan I am on anymore.",
    "I was charged twice for my last order please refund the extra charge.",
    "Why did the refund window get shorter without any warning? This feels really unfair.",
    "I tried to downgrade from the Pro tier back to the Basic tier and it would not let me.",
    "The shipping address on my order is wrong can you update it?",
    "I am frustrated because the new subscription tier does not include the feature I was promised.",
    "My order is delayed and I need it by Friday for a gift.",
    "Can you explain the difference between the new subscription tiers? The pricing page is not clear at all.",
    "I received the wrong item in my package please send the correct one.",
    "The refund window policy change is disappointing and confusing, how many days do I actually get now?",
    "Can you tell me when my order will ship out?",
    "I am stuck on the legacy tier and support said I need to manually request the new tier upgrade.",
    "The tracking link says delivered but I never received the package.",
    "Ever since the subscription tiers launched I cannot find where to view my current plan details.",
    "I want to cancel my order before it ships.",
    "This new refund window is terrible, I missed it and the confirmation email never mentioned any change.",
    "My invoice shows an incorrect billing amount please review it.",
]

# --- Signal definitions --------------------------------------------------
# Two keyword groups, watched separately because they mean different things:
# "policy" vocabulary signals a product/process change; "negative_sentiment"
# signals rising frustration, which can show up independent of any actual
# policy change.
KEYWORD_GROUPS = {
    "policy": ["tier", "subscription", "refund window"],
    "negative_sentiment": ["frustrated", "unacceptable", "disappointed", "terrible", "unfair"],
}

# How much each signal counts toward the combined alert score. These are a
# judgment call a real team would tune against its own incident history --
# see "Ideas to make it your own" below and the README's tuning discussion.
SIGNAL_WEIGHTS = {
    "length_shift": 0.15,
    "policy_keyword_shift": 0.30,
    "negative_sentiment_keyword_shift": 0.35,
    "question_mark_shift": 0.20,
}

ALERT_THRESHOLD = 0.15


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
    matches = sum(
        1 for t in tickets if any(k in t.lower() for k in keywords_lower)
    )
    return matches / len(tickets)


def question_mark_rate(tickets):
    """Fraction (0.0-1.0) of tickets that contain a '?' -- a rough proxy for
    confused or uncertain customers, independent of specific vocabulary."""
    if not tickets:
        return 0.0
    return sum(1 for t in tickets if "?" in t) / len(tickets)


def compute_signals(baseline, current, keyword_groups):
    """Compute one shift value per tracked signal and return them in a flat
    dict keyed by signal name, matching the keys used in SIGNAL_WEIGHTS."""
    signals = {}

    baseline_len = average_word_length(baseline)
    current_len = average_word_length(current)
    signals["length_shift"] = (
        abs(current_len - baseline_len) / baseline_len if baseline_len else 0.0
    )

    for group_name, keywords in keyword_groups.items():
        baseline_freq = keyword_frequency(baseline, keywords)
        current_freq = keyword_frequency(current, keywords)
        signals[f"{group_name}_keyword_shift"] = abs(current_freq - baseline_freq)

    baseline_q = question_mark_rate(baseline)
    current_q = question_mark_rate(current)
    signals["question_mark_shift"] = abs(current_q - baseline_q)

    return signals


def weighted_alert_score(signals, weights):
    """Combine per-signal shifts into one weighted score. Signals with no
    assigned weight are ignored, not silently zero-weighted by accident --
    that's a deliberate design choice so a typo in a signal name is loud."""
    total = 0.0
    for name, value in signals.items():
        if name not in weights:
            raise KeyError(f"No weight configured for signal '{name}'")
        total += value * weights[name]
    return total


def flag_alert(score, threshold=ALERT_THRESHOLD):
    return score >= threshold


def main():
    signals = compute_signals(BASELINE_TICKETS, CURRENT_TICKETS, KEYWORD_GROUPS)
    score = weighted_alert_score(signals, SIGNAL_WEIGHTS)

    print("=== Multi-Signal Weighted Drift Alert ===")
    print(f"Baseline tickets: {len(BASELINE_TICKETS)}   Current tickets: {len(CURRENT_TICKETS)}")
    print()
    print(f"{'Signal':<34}{'Shift':>8}{'Weight':>9}{'Contribution':>14}")
    for name, value in signals.items():
        weight = SIGNAL_WEIGHTS[name]
        contribution = value * weight
        print(f"{name:<34}{value:>7.1%}{weight:>9.2f}{contribution:>13.3f}")
    print("-" * 65)
    print(f"{'Weighted alert score':<34}{'':>8}{'':>9}{score:>13.3f}")
    print(f"Alert threshold: {ALERT_THRESHOLD}")
    print()

    if flag_alert(score):
        print("ALERT: weighted drift score crossed the threshold.")
        print("-> The biggest individual contributor is worth checking first --")
        print("   see the per-signal breakdown above before assuming it's all one cause.")
    else:
        print("No alert -- weighted drift score is still under threshold.")


if __name__ == "__main__":
    main()
