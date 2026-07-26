"""Reference solution for the contract-testing Pro-path project.

See starter.py for the full problem description. This file fills in both
TODOs: a provider-side verifier and a consumer-side stub client, both built
directly from contract.json, with neither the provider nor the consumer
service ever running together.
"""

import json


PY_TYPE_NAMES = {"int": int, "str": str, "float": float, "bool": bool}


def load_contract(path="contract.json"):
    with open(path) as f:
        return json.load(f)


def verify_provider_against_contract(contract, real_estimate_fn):
    """Verify the REAL provider function against every interaction in the
    contract. Returns a list of failure strings (empty == everything passed).
    """
    failures = []

    for interaction in contract["interactions"]:
        description = interaction["description"]
        expected = interaction["response"]
        actual = real_estimate_fn(interaction["request"])

        if actual.get("status") != expected["status"]:
            failures.append(
                f"[{description}] expected status={expected['status']!r}, "
                f"got status={actual.get('status')!r}"
            )
            continue

        if expected["status"] == "error":
            if actual.get("error_code") != expected.get("error_code"):
                failures.append(
                    f"[{description}] expected error_code="
                    f"{expected.get('error_code')!r}, got "
                    f"{actual.get('error_code')!r}"
                )
            continue

        # status == "ok": check every field the contract says consumers
        # depend on is present, with the right type. Extra fields the
        # provider adds later are fine -- the contract only constrains what
        # consumers actually rely on existing.
        actual_body = actual.get("body", {})
        for field, type_name in expected.get("body_types", {}).items():
            expected_type = PY_TYPE_NAMES[type_name]
            if field not in actual_body:
                failures.append(
                    f"[{description}] response body is missing required "
                    f"field {field!r} that a consumer depends on"
                )
            elif not isinstance(actual_body[field], expected_type):
                failures.append(
                    f"[{description}] field {field!r} should be of type "
                    f"{type_name}, got {type(actual_body[field]).__name__} "
                    f"({actual_body[field]!r})"
                )

    return failures


def build_stub_client_from_contract(contract):
    """Return a callable stub_client(request) -> response for the consumer's
    own tests, sourced entirely from the contract's interactions."""

    def stub_client(request):
        for interaction in contract["interactions"]:
            if interaction["request"] == request:
                return interaction["response"]
        raise ValueError(
            "No interaction in the contract matches this request -- either "
            "the consumer is sending something outside the agreed contract, "
            "or the contract needs a new interaction added to cover it: "
            f"{request!r}"
        )

    return stub_client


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

    print()
    print("--- Demonstrating what a contract break looks like ---")

    def broken_get_shipping_estimate(request):
        """Simulates the shipping team renaming estimated_days ->
        days_to_deliver, exactly the break described in the chapter."""
        response = get_shipping_estimate(request)
        if response["status"] == "ok":
            body = response["body"]
            body["days_to_deliver"] = body.pop("estimated_days")
        return response

    broken_failures = verify_provider_against_contract(
        contract, broken_get_shipping_estimate
    )
    for f in broken_failures:
        print(f"FAIL (expected): {f}")
