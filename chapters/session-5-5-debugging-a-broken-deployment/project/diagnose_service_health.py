#!/usr/bin/env python3
"""
Session 5.5 Project (Pro path) -- Diagnose a Service With No Healthy
Endpoints (starter).

Read scenario.md in full first. This extends the Core exercise's
classifier to a subtler, real failure mode: a Pod that shows `Running` in
`kubectl get pods` -- never crashing, `RESTARTS: 0` -- but is failing its
readiness probe, so it's never counted as a healthy Endpoint behind its
Service. The Service ends up with zero Endpoints, and every connection to
it fails or hangs, even though every Pod "looks" fine at a glance.

Standard library only. No cluster, no network calls -- just run:

    python diagnose_service_health.py

Fill in the TODOs below.
"""

# ---------------------------------------------------------------------------
# Fixture data, shaped like real `kubectl get pods` / `describe pod` /
# `get endpoints` output for the payments-api scenario in scenario.md.
# ---------------------------------------------------------------------------

PODS = [
    {
        "name": "payments-api-6b9d7f5c8-2kxqp",
        "status": "Running",
        "ready": "0/1",
        "restarts": 0,
        "conditions": {"Initialized": True, "Ready": False, "ContainersReady": False, "PodScheduled": True},
        "events": [
            {"type": "Normal", "reason": "Started", "message": "Started container payments-api"},
            {"type": "Warning", "reason": "Unhealthy", "message": "Readiness probe failed: HTTP probe failed with statuscode: 503"},
        ],
    },
    {
        "name": "payments-api-6b9d7f5c8-8vwmn",
        "status": "Running",
        "ready": "0/1",
        "restarts": 0,
        "conditions": {"Initialized": True, "Ready": False, "ContainersReady": False, "PodScheduled": True},
        "events": [
            {"type": "Normal", "reason": "Started", "message": "Started container payments-api"},
            {"type": "Warning", "reason": "Unhealthy", "message": "Readiness probe failed: HTTP probe failed with statuscode: 503"},
        ],
    },
    {
        "name": "payments-api-6b9d7f5c8-qz4lt",
        "status": "Running",
        "ready": "0/1",
        "restarts": 0,
        "conditions": {"Initialized": True, "Ready": False, "ContainersReady": False, "PodScheduled": True},
        "events": [
            {"type": "Normal", "reason": "Started", "message": "Started container payments-api"},
            {"type": "Warning", "reason": "Unhealthy", "message": "Readiness probe failed: HTTP probe failed with statuscode: 503"},
        ],
    },
]

SERVICE = {
    "name": "payments-api-svc",
    "selector": {"app": "payments-api"},
    "pod_labels": {"app": "payments-api"},  # what the Pods above are actually labeled
    "endpoints": [],  # kubectl get endpoints shows <none>
}


def diagnose_service_health(pods, service):
    """
    TODO: Given the list of Pod fixture dicts and the Service fixture dict
    above, return a dict:

        {
            "selector_matches_pods": <bool>,  # does service["selector"] == service["pod_labels"]?
            "any_pod_ready": <bool>,          # is scenario["ready"] "N/N" (all ready) for ANY pod?
            "endpoint_count": <int>,          # len(service["endpoints"])
            "diagnosis": <str>,               # one of the failure_mode labels below
            "explanation": <str>,             # 2-4 sentences, see requirements below
        }

    Use "diagnosis" labels:
      - "selector_mismatch"  -- selector doesn't match pod_labels at all
                                (Session 5.2's bug -- rule this out first)
      - "not_ready"          -- selector matches, but zero pods are
                                fully ready (this scenario)
      - "healthy"            -- selector matches AND at least one pod is
                                fully ready AND endpoint_count > 0

    Your "explanation" must explicitly state, in your own words:
      1. That every Pod shows STATUS "Running" with RESTARTS 0 (i.e. this
         is NOT a crash loop -- the container process itself is fine).
      2. That READY is "0/1" on every Pod because of a failing
         *readiness* probe (cite the Unhealthy event text), which is a
         different signal than the container being alive.
      3. Why the Service correctly has zero Endpoints as a *result* of
         that -- not a selector bug -- and why "kubectl get pods showing
         Running" was not sufficient evidence to call this healthy.

    Hint: reuse the same "check status first, then events" reasoning from
    the Core exercise, but note that here `status` alone (Running) is
    NOT enough -- you also need each pod's `ready` field and its
    conditions/events before you can conclude anything.
    """
    # TODO: implement the diagnosis described above
    raise NotImplementedError("diagnose_service_health is not implemented yet")


def print_diagnosis(result):
    print(f"Selector matches Pod labels: {result['selector_matches_pods']}")
    print(f"Any Pod fully ready:         {result['any_pod_ready']}")
    print(f"Service endpoint count:      {result['endpoint_count']}")
    print(f"Diagnosis:                   {result['diagnosis']}")
    print("Explanation:")
    print(f"  {result['explanation']}")


def main():
    result = diagnose_service_health(PODS, SERVICE)
    print_diagnosis(result)


if __name__ == "__main__":
    main()
