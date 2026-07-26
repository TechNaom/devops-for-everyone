"""The order-service's real implementation (the "consumer" side).

This code lives in a completely different repo/service from
shipping_service.py in a real system -- it never imports it directly. In
production it would call the shipping service over HTTP; in this project,
`shipping_client` is injected so the same summarize_shipping() logic can be
tested against either the real service or a contract-based stub.
"""


def build_shipping_request(order):
    """Build the request this service sends to the shipping service."""
    return {
        "operation": "get_shipping_estimate",
        "body": {
            "order_id": order["id"],
            "destination_zip": order.get("destination_zip"),
            "weight_kg": order["weight_kg"],
        },
    }


def summarize_shipping(order, shipping_client):
    """Ask shipping_client for an estimate and return a human-readable line.

    shipping_client is any callable request -> response with the shape this
    service's contract with shipping-service defines -- the real
    shipping_service.get_shipping_estimate in production, or a contract-based
    stub in this service's own tests.
    """
    request = build_shipping_request(order)
    response = shipping_client(request)

    if response["status"] != "ok":
        raise ValueError(f"shipping estimate failed: {response.get('error_code')}")

    body = response["body"]
    return (
        f"Order {order['id']} ships via {body['carrier']} in "
        f"{body['estimated_days']} day(s) (${body['cost_cents'] / 100:.2f})"
    )
