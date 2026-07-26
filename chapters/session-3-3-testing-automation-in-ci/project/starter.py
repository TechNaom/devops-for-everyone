"""Pro-path project: contract testing between order-service and
shipping-service, WITHOUT running both services together.

You're given three files that already work:
  - contract.json      the shared contract both sides agree to
  - shipping_service.py the shipping team's real implementation (provider)
  - order_service.py    the order team's real implementation (consumer)

Your job is this file: two functions that let each side verify itself
against contract.json in total isolation from the other service.

    verify_provider_against_contract(contract, real_estimate_fn)
        Runs in shipping-service's OWN CI pipeline. Calls the real
        get_shipping_estimate() for every interaction in the contract and
        checks the real response matches what the contract says consumers
        depend on. Never imports or runs order_service.py.

    build_stub_client_from_contract(contract)
        Runs in order-service's OWN CI pipeline / test suite. Returns a
        fake "shipping client" callable, built entirely from the contract's
        example interactions, that order_service.py's summarize_shipping()
        can call instead of a real network request. Never imports or runs
        shipping_service.py.

Fill in both TODOs, then run this file directly:

    python starter.py
"""

import json


PY_TYPE_NAMES = {"int": int, "str": str, "float": float, "bool": bool}


def load_contract(path="contract.json"):
    with open(path) as f:
        return json.load(f)


def verify_provider_against_contract(contract, real_estimate_fn):
    """Verify the REAL provider function against every interaction in the
    contract. Return a list of human-readable failure strings (empty list
    means every interaction passed).

    For each interaction in contract["interactions"]:
      1. Call real_estimate_fn(interaction["request"]).
      2. If interaction["response"]["status"] == "ok": check the real
         response's "status" matches, and every key named in
         interaction["response"]["body_types"] is present in the real
         response's "body" AND has the expected Python type (use
         PY_TYPE_NAMES to map the string type name to an actual type for
         isinstance()).
      3. If interaction["response"]["status"] == "error": check the real
         response's "status" and "error_code" match exactly.
      4. Append a clear failure message (naming the interaction's
         "description") for anything that doesn't match -- don't just
         return False with no explanation.
    """
    # TODO: implement this function
    raise NotImplementedError


def build_stub_client_from_contract(contract):
    """Return a callable stub_client(request) -> response, built from the
    contract's own interactions, for the CONSUMER's tests to use instead of
    a real network call to shipping-service.

    Match an incoming request to the interaction in the contract whose
    "request" dict is equal to it, and return that interaction's "response"
    dict verbatim. If no interaction matches, raise a clear error --
    silently returning some default would defeat the purpose of a stub
    that's supposed to reflect only what's actually in the contract.
    """
    # TODO: implement this function
    raise NotImplementedError


if __name__ == "__main__":
    from shipping_service import get_shipping_estimate
    from order_service import summarize_shipping

    contract = load_contract()

    print("--- Provider-side: verifying shipping_service against contract.json ---")
    failures = verify_provider_against_contract(contract, get_shipping_estimate)
    if failures:
        for f in failures:
            print(f"FAIL: {f}")
    else:
        print("PASS: shipping_service honors every interaction in the contract.")

    print()
    print("--- Consumer-side: exercising order_service against a contract-based stub ---")
    stub_client = build_stub_client_from_contract(contract)
    order = {"id": "ORD-1001", "destination_zip": "94103", "weight_kg": 2.5}
    print(summarize_shipping(order, stub_client))
