"""The shipping-service's real implementation (the "provider" side).

This is the actual production code the shipping team owns and can change
freely -- as long as it keeps honoring contract.json, which is the whole
point of this project. Nothing here needs to change for the exercise;
you're building the verification test that watches it, not this file.
"""


def get_shipping_estimate(request):
    """Given a request dict shaped like contract.json's "request", return
    a response dict shaped like contract.json's "response"."""
    body = request.get("body", {})

    if "destination_zip" not in body:
        return {"status": "error", "error_code": "MISSING_FIELD"}

    weight_kg = body.get("weight_kg", 0)
    estimated_days = 2 if weight_kg < 5 else 4
    cost_cents = int(500 + weight_kg * 120)

    return {
        "status": "ok",
        "body": {
            "estimated_days": estimated_days,
            "carrier": "GlobalFreight",
            "cost_cents": cost_cents,
        },
    }
