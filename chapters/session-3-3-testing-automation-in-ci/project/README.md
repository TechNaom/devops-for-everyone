# Project: Contract Test Between Order-Service and Shipping-Service

The Pro-path build for this session: design and implement a contract test
between two services you define, verifying the contract holds **without**
spinning up either service in full — exactly the technique Part 2 of the
lesson covers, applied to a concrete pair of services.

## What you're given

- `contract.json` — the shared contract. This is the single source of
  truth: what `order-service` (the consumer) actually depends on from
  `shipping-service` (the provider), expressed as concrete example
  interactions plus the field types consumers rely on.
- `shipping_service.py` — the shipping team's real implementation. Complete,
  correct, unchanged by this exercise.
- `order_service.py` — the order team's real implementation. Complete,
  correct, unchanged by this exercise.
- `starter.py` — the file you fill in. Two functions with `TODO`s.

## The task

Fill in both functions in `starter.py`:

1. **`verify_provider_against_contract(contract, real_estimate_fn)`** — the
   check that would run in `shipping-service`'s own CI pipeline. It calls
   the real `get_shipping_estimate()` for every interaction in the contract
   and checks the real response actually matches what the contract says
   consumers depend on — never importing or running `order_service.py` at
   all.
2. **`build_stub_client_from_contract(contract)`** — the check that would
   run in `order-service`'s own test suite. It returns a fake shipping
   client, built entirely from the contract's example interactions, that
   `order_service.py`'s `summarize_shipping()` can call instead of a real
   network request — never importing or running `shipping_service.py`.

Run it once you're done:

```
python starter.py
```

## What "done" looks like

```
--- Provider-side: verifying shipping_service against contract.json ---
PASS: shipping_service honors every interaction in the contract.

--- Consumer-side: exercising order_service against a contract-based stub ---
Order ORD-1001 ships via GlobalFreight in 2 day(s) ($8.00)
```

## Prove the contract actually catches a real break

Once both functions work, simulate the exact break described in the lesson:
the shipping team renames `estimated_days` to `days_to_deliver` in their
response. `solution.py` includes a `broken_get_shipping_estimate` wrapper
that does exactly this — run `python solution.py` (after checking your own
implementation matches its behavior) and confirm your
`verify_provider_against_contract` correctly reports a failure naming the
missing `estimated_days` field, without ever needing `order_service.py` or a
real network call to detect it.

## Ideas to make it your own

- Add a third interaction to `contract.json` for a different failure mode
  (e.g. an invalid `weight_kg`, like a negative number) and extend both
  `shipping_service.py` and your verifier to cover it.
- Add a `cost_cents` upper-bound expectation to the contract (e.g. "must be
  under 10000") and extend `verify_provider_against_contract` to check
  value constraints, not just types — this is closer to what real contract-
  testing tools like Pact support via "matching rules."
- Think through what should happen if `order-service` starts sending a
  request shape the contract doesn't have an interaction for at all. Should
  `build_stub_client_from_contract` fail loudly (as this project's version
  does), or fall back to some default? Explain your reasoning — there's a
  real trade-off between catching drift immediately and being resilient to
  new-but-compatible requests.

## Why this project matters

This is the actual mechanics of contract testing, not just the concept.
Notice that at no point did you need to run both services simultaneously,
provision a shared test environment, or write a slow end-to-end test — the
contract file is the entire coordination mechanism between two teams that
may not even work in the same building. That's exactly what makes contract
testing scale to dozens of services in a way pairwise end-to-end testing
cannot.
