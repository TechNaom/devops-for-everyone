# Sample Run Log: Session 3.6 Pipeline

This is a worked reference showing exactly what each of the three scenarios from Task 4 (and Part 3's "done well vs. done technically" contrast) actually look like when the pipeline runs — so you can compare your own PR's CI logs against something concrete, not just a description.

---

## Scenario 1 — Everything passes

`unit-tests` job:

```
$ flake8 --max-line-length=100 service
$ pytest service/tests -q
...........                                                              [100%]
11 passed in 0.11s
```

`model-gate` job (starts only after `unit-tests` above succeeded, because of `needs: unit-tests`):

```
$ pytest model_gate/tests -q
......                                                                   [100%]
6 passed in 0.04s

$ python model_gate/model_gate.py
Golden dataset size: 10
Accuracy:            100.0%
Required threshold:  85.0%

  [OK  ] expected=urgent      predicted=urgent      The site is completely down, this is urgent!!
  [OK  ] expected=not_urgent  predicted=not_urgent  Can you help me change my email address when you g
  [OK  ] expected=urgent      predicted=urgent      CRITICAL: production database outage, need help im
  [OK  ] expected=not_urgent  predicted=not_urgent  Just wanted to say thanks for the great support la
  [OK  ] expected=urgent      predicted=urgent      App crashed and I cannot log in, please help asap
  [OK  ] expected=not_urgent  predicted=not_urgent  What's your refund policy?
  [OK  ] expected=urgent      predicted=urgent      Everything is broken after the update, nothing wor
  [OK  ] expected=not_urgent  predicted=not_urgent  Looking for a coupon code for my next order
  [OK  ] expected=urgent      predicted=urgent      Payment failed and I need this resolved immediatel
  [OK  ] expected=not_urgent  predicted=not_urgent  How do I update my shipping address on file?

PASS: accuracy 100.0% meets the required 85.0% threshold.
```

Both required checks green. Merge button unlocks (pending review).

---

## Scenario 2 — A broken unit test (fail-fast in action)

`unit-tests` job:

```
$ pytest service/tests -q
F..........                                                              [100%]
================================== FAILURES ===================================
_____________________________ test_apply_discount_gold _____________________________

    def test_apply_discount_gold():
>       assert apply_discount(100.00, "gold") == 90.00
E       assert 88.0 == 90.00

service/tests/test_pricing.py:23: AssertionError
1 failed, 10 passed in 0.09s
```

(This is what you'd see if, say, the "gold" discount rate in `TIERS` was accidentally edited from `0.10` to `0.12`.)

`model-gate` job:

```
This run was skipped: it needs the `unit-tests` job to succeed first.
```

Notice what *didn't* happen: no compute was spent scoring the model against the golden dataset, because the cheaper check already told us this PR isn't mergeable. That's the entire point of `needs: unit-tests`.

---

## Scenario 3 — A regressed model (the gate actually gates)

`unit-tests` job: passes as in Scenario 1 (unchanged).

`model-gate` job:

```
$ pytest model_gate/tests -q
......                                                                   [100%]
6 passed in 0.04s

$ python model_gate/model_gate.py
Golden dataset size: 10
Accuracy:            80.0%
Required threshold:  85.0%

  [OK  ] expected=urgent      predicted=urgent      The site is completely down, this is urgent!!
  [OK  ] expected=not_urgent  predicted=not_urgent  Can you help me change my email address when you g
  [MISS] expected=urgent      predicted=not_urgent  CRITICAL: production database outage, need help im
  [OK  ] expected=not_urgent  predicted=not_urgent  Just wanted to say thanks for the great support la
  [OK  ] expected=urgent      predicted=urgent      App crashed and I cannot log in, please help asap
  [OK  ] expected=not_urgent  predicted=not_urgent  What's your refund policy?
  [OK  ] expected=urgent      predicted=urgent      Everything is broken after the update, nothing wor
  [OK  ] expected=not_urgent  predicted=not_urgent  Looking for a coupon code for my next order
  [MISS] expected=urgent      predicted=not_urgent  Payment failed and I need this resolved immediatel
  [OK  ] expected=not_urgent  predicted=not_urgent  How do I update my shipping address on file?

FAIL: accuracy 80.0% is below the required 85.0% threshold. This model does not pass the gate.
```

Exit code 1. The job goes red, it's a required status check, and the merge button stays locked — even though `unit-tests` was fully green. This is the "AND," not "OR," in "tests a Python service AND validates a model artifact before allowing merge": either failure alone is enough to block the merge.

---

## What to compare your own log against

If your `model-gate` failure output doesn't include the accuracy number, the threshold, and a per-row breakdown of exactly which examples were missed, go back and check `model_gate.py` — that specificity is not a nice-to-have, it's the difference this session's Part 3 draws between "done well" and "done technically."
