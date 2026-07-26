# Test Suite Rebalancing Plan — `test_checkout_e2e.py`

Fill in every section below. Be specific — "some tests should be unit tests"
is not a plan; "test X should become a direct unit test of function Y because
Z" is.

## 1. Current shape

Count the current suite: how many tests total, and how many of those are
true unit tests (no shared setup, no I/O, no simulated external calls,
testing exactly one function/branch) vs. tests that go through the full
`_run_full_checkout()` path?

- Total tests:
- True unit tests:
- Full-flow ("E2E-style") tests:

## 2. Per-test classification

For each test currently in `test_checkout_e2e.py`, classify what it's
*actually* trying to verify, and what layer that verification belongs at.

| Test name | What it's actually checking | Correct layer | Why |
|---|---|---|---|
| `test_checkout_single_item_california` | | | |
| `test_checkout_single_item_oregon_no_tax` | | | |
| `test_checkout_multi_item_new_york` | | | |
| `test_checkout_germany_higher_tax_rate` | | | |
| `test_checkout_heavy_item_shipping_scales_with_weight` | | | |
| `test_checkout_large_order_total_is_reasonable` | | | |
| `test_checkout_rejects_invalid_address_via_full_flow` | | | |
| `test_checkout_payment_declined_for_free_item_via_full_flow` | | | |
| `test_apply_shipping_rule_rejects_zero_weight` | | | |

## 3. Keep / push down / cut

- **Keep as full-flow (E2E-style) tests:** which ones, if any, genuinely need
  to exercise the whole `Order.finalize()` + payment path together, and why?
  (Hint: there's a real argument for keeping at least one — name it and
  justify it, don't just keep all of them "to be safe.")
- **Push down to unit tests:** which tests are really testing one function's
  logic (a tax rate, a shipping formula, an address rule, a payment decline
  rule) and should be rewritten as direct, isolated unit tests against that
  one function?
- **Cut entirely:** any tests that are redundant once the above tests exist
  (testing the same behavior twice, once at each layer, with no added value)?

## 4. The two worst offenders

Name the two tests you consider the worst violations of the testing pyramid
in this file, and explain specifically why — cite the actual cost (diagnosis
time, runtime, brittleness) each one imposes as currently written.

1.
2.

## 5. Refactor

Actually rewrite the two worst offenders you named in Section 4 as proper
unit tests, in a new file `test_checkout.py` in this same directory. Each
new unit test should:

- Import the specific function it's really testing directly (not go through
  `Order`/`fake_payment_gateway_charge` at all, unless the function under
  test genuinely is `Order.finalize()`'s own wiring logic).
- Assert on exactly one behavior, not a blob of subtotal+tax+shipping+charge
  all in one test.
- Run in a fraction of the time the original full-flow version did.

## 6. What this plan does and doesn't fix

Be honest: does your rebalancing plan eliminate the need for *any* full-flow
tests, or does it just right-size how many there are? What's the argument
for keeping at least one true end-to-end test even after this rebalancing?
