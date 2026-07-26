# Test Suite Rebalancing Plan — `test_checkout_e2e.py` (Reference Solution)

Your own wording should differ — what matters is whether you identified the
same underlying problems and proposed comparably specific fixes.

## 1. Current shape

- Total tests: 9
- True unit tests: 1 (`test_apply_shipping_rule_rejects_zero_weight`)
- Full-flow ("E2E-style") tests: 8

That's roughly an inverted pyramid on its own scale — 8:1 full-flow-to-unit,
when a healthy suite would look closer to the reverse.

## 2. Per-test classification

| Test name | What it's actually checking | Correct layer | Why |
|---|---|---|---|
| `test_checkout_single_item_california` | `calculate_tax` + `apply_shipping_rule` for one region | Unit (split into two) | Neither tax nor shipping math needs an `Order` or a payment call to verify |
| `test_checkout_single_item_oregon_no_tax` | `calculate_tax` returns 0 for a zero-rate region | Unit | Single-function, single-branch behavior |
| `test_checkout_multi_item_new_york` | Subtotal aggregation across multiple line items + NY tax/shipping rates | Unit (subtotal covered by `Order`-level unit test; tax/shipping already covered by dedicated unit tests) | Multi-item aggregation is simple arithmetic, not a real integration concern |
| `test_checkout_germany_higher_tax_rate` | `calculate_tax` for a different rate table entry | Unit | Same function, different input — a parametrized unit test, not a new flow |
| `test_checkout_heavy_item_shipping_scales_with_weight` | `apply_shipping_rule`'s per-kg scaling | Unit | Pure function, one behavior |
| `test_checkout_large_order_total_is_reasonable` | A vague sanity check (`total > subtotal`) | Cut | Doesn't test any specific behavior precisely enough to justify existing at all, at any layer |
| `test_checkout_rejects_invalid_address_via_full_flow` | `validate_address`'s missing-field rule | Unit | Address validation is a pure function; testing it through `Order.finalize()` adds cost with no added confidence |
| `test_checkout_payment_declined_for_free_item_via_full_flow` | `fake_payment_gateway_charge`'s decline rule | Unit | The test doesn't even reliably exercise the decline path as originally written (see Section 4) |
| `test_apply_shipping_rule_rejects_zero_weight` | Already a correct unit test | Unit (keep as-is) | This one was right from the start |

## 3. Keep / push down / cut

- **Keep as full-flow:** one test verifying that `Order.finalize()`'s output
  flows correctly into `fake_payment_gateway_charge()` — the seam between
  checkout math and the payment call is the one thing no unit test above
  actually covers, since each unit test stops at one function's boundary.
- **Push down to unit tests:** all tax-rate checks → `calculate_tax()`
  directly; all shipping checks → `apply_shipping_rule()` directly; the
  address-validation check → `validate_address()` directly; the payment
  decline check → `fake_payment_gateway_charge()` directly; the
  multi-item aggregation → a focused `Order.finalize()` test that checks
  the wiring, not the individual math.
- **Cut entirely:** `test_checkout_large_order_total_is_reasonable` — its
  only assertion (`total > subtotal`) is true by construction any time tax
  or shipping is non-negative, so it can never meaningfully fail and adds
  runtime for zero verification value.

## 4. The two worst offenders

1. **`test_checkout_payment_declined_for_free_item_via_full_flow`** — the
   worst offender by a wide margin. It's *named* for testing a decline path,
   builds a full `Order`, runs the full flow, and then the actual assertion
   (`charge["status"] == "charged"`) doesn't even test what the test name
   claims — the item's shipping and tax still produce a positive charge, so
   the "decline" behavior is never actually exercised. A slow, indirect test
   that also silently doesn't test what it claims to is the single most
   expensive kind of test to have in a suite: it costs runtime, gives false
   confidence, and the bug in the test itself would likely go unnoticed
   because it still passes.
2. **`test_checkout_rejects_invalid_address_via_full_flow`** — a one-line
   validation rule (`validate_address` rejects an empty `line1`) tested
   through building a full `Order` and calling `finalize()`, when a direct
   call to `validate_address({...})` would verify the exact same rule in a
   fraction of the time, with a failure message that points straight at the
   function instead of an opaque `Exception` raised somewhere inside
   `finalize()`.

## 5. Refactor

See `test_checkout.py` in this folder — 21 tests total, almost all unit
tests, one integration-style test for `Order.finalize()`'s own wiring, and
exactly one true full-flow test kept and explicitly justified in a comment.
Total suite runtime dropped from ~0.89s (9 tests, most going through a
simulated 50ms payment call plus a 50ms "UI settle" sleep) to ~0.39s for
more than double the tests — and the real-world version of this gap, once
you're talking about actual network calls and a real browser instead of
`time.sleep()` stand-ins, is the difference between a 30-second pipeline and
a 30-minute one for the equivalent coverage.

## 6. What this plan does and doesn't fix

This rebalancing doesn't eliminate full-flow tests entirely — it right-sizes
how many exist, from 8 down to 1. The argument for keeping that one: unit
tests, by design, isolate each function from its neighbors, which means none
of them can catch a bug in how `Order.finalize()`'s output is actually
plumbed into `fake_payment_gateway_charge()` (e.g., passing the wrong field,
or passing `subtotal` instead of `total`). That's a real risk that only
shows up when the pieces run together for real, so it earns exactly one
test, not zero and not eight.
