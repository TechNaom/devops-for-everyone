#!/usr/bin/env python3
"""
Session 5.5 Project (Pro path) -- Diagnose a Service With No Healthy
Endpoints (reference solution).

See scenario.md for the full task description. Standard library only.
"""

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
    "pod_labels": {"app": "payments-api"},
    "endpoints": [],
}


def _is_fully_ready(pod):
    ready_str = pod["ready"]  # e.g. "0/1" or "1/1"
    ready_count, total_count = ready_str.split("/")
    return ready_count == total_count and int(total_count) > 0


def _readiness_failure_message(pod):
    for event in pod["events"]:
        if event["reason"] == "Unhealthy":
            return event["message"]
    return None


def diagnose_service_health(pods, service):
    selector_matches_pods = service["selector"] == service["pod_labels"]
    any_pod_ready = any(_is_fully_ready(pod) for pod in pods)
    endpoint_count = len(service["endpoints"])

    if not selector_matches_pods:
        return {
            "selector_matches_pods": False,
            "any_pod_ready": any_pod_ready,
            "endpoint_count": endpoint_count,
            "diagnosis": "selector_mismatch",
            "explanation": (
                "The Service's selector does not match the Pods' actual labels "
                "at all -- this is the Session 5.2 failure mode (a typo or a "
                "renamed label on one side only), and it's the first thing to "
                "rule out before looking at readiness at all."
            ),
        }

    if selector_matches_pods and not any_pod_ready and endpoint_count == 0:
        all_running_no_restarts = all(
            pod["status"] == "Running" and pod["restarts"] == 0 for pod in pods
        )
        sample_message = _readiness_failure_message(pods[0]) or "a failing readiness probe"
        explanation = (
            "Every Pod shows STATUS Running with RESTARTS 0, so this is not "
            "a crash loop -- the container process itself has been alive and "
            "stable the whole time. "
            if all_running_no_restarts
            else "The Pods are not all stably Running, which changes the picture. "
        )
        explanation += (
            f"READY is 0/1 on every Pod specifically because of a failing "
            f"*readiness* probe (\"{sample_message}\"), which is a distinct "
            "signal from the container being alive -- a container can run "
            "forever while consistently failing to report itself ready. "
        )
        explanation += (
            "The Service's selector correctly matches these Pods' labels, so "
            "this is NOT a selector-mismatch bug; the Service has zero "
            "Endpoints as the correct, designed *result* of zero Pods "
            "currently passing their readiness check -- Kubernetes "
            "deliberately excludes not-ready Pods from receiving traffic. "
            "`kubectl get pods` showing Running on its own was not sufficient "
            "evidence of health here: the READY column and the Unhealthy "
            "events were the evidence that actually mattered, and a glance "
            "at STATUS alone would have missed this entirely."
        )
        return {
            "selector_matches_pods": True,
            "any_pod_ready": False,
            "endpoint_count": 0,
            "diagnosis": "not_ready",
            "explanation": explanation,
        }

    return {
        "selector_matches_pods": True,
        "any_pod_ready": True,
        "endpoint_count": endpoint_count,
        "diagnosis": "healthy",
        "explanation": (
            "The selector matches, at least one Pod is fully ready, and the "
            "Service has at least one Endpoint -- traffic has somewhere real "
            "to go."
        ),
    }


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
