#!/usr/bin/env python3
"""
Session 5.5 Exercise -- Pod Diagnostic Classifier (reference solution).

See ../../exercises/week-05/session-5.5/README.md for the full task
description. Standard library only.
"""

# ---------------------------------------------------------------------------
# Fixture data: simulated kubectl output for five different Pods.
# ---------------------------------------------------------------------------

SCENARIOS = [
    {
        "name": "billing-svc-7c9d8f6b7-2kxqp",
        "ready": "0/1",
        "status": "ImagePullBackOff",
        "restarts": 0,
        "events": [
            {"type": "Normal", "reason": "Scheduled", "message": "Successfully assigned billing/billing-svc-7c9d8f6b7-2kxqp to node-3"},
            {"type": "Normal", "reason": "Pulling", "message": 'Pulling image "ghcr.io/example/billing-svc:1.4.2"'},
            {"type": "Warning", "reason": "Failed", "message": 'Failed to pull image "ghcr.io/example/billing-svc:1.4.2": pull access denied, repository does not exist or may require authorization'},
            {"type": "Warning", "reason": "BackOff", "message": "Back-off pulling image \"ghcr.io/example/billing-svc:1.4.2\""},
        ],
        "logs_current": None,
        "logs_previous": None,
    },
    {
        "name": "reco-api-7d8f9c6b45-4kxqp",
        "ready": "0/1",
        "status": "CrashLoopBackOff",
        "restarts": 6,
        "events": [
            {"type": "Normal", "reason": "Pulled", "message": 'Container image "ghcr.io/example/reco-api:2.3.1" already present on machine'},
            {"type": "Normal", "reason": "Created", "message": "Created container reco-api"},
            {"type": "Normal", "reason": "Started", "message": "Started container reco-api"},
            {"type": "Warning", "reason": "BackOff", "message": "Back-off restarting failed container reco-api in pod reco-api-7d8f9c6b45-4kxqp"},
        ],
        "logs_current": "",
        "logs_previous": (
            '{"level":"info","msg":"starting reco-api","version":"2.3.1"}\n'
            '{"level":"info","msg":"loading configuration from environment"}\n'
            '{"level":"fatal","msg":"failed to connect to redis",'
            '"error":"dial tcp: lookup redis-cache.prod.svc.cluster.local:6379: no such host"}'
        ),
    },
    {
        "name": "gpu-trainer-9f4d2c8a1-vb7lm",
        "ready": "0/1",
        "status": "Pending",
        "restarts": 0,
        "events": [
            {"type": "Warning", "reason": "FailedScheduling", "message": "0/6 nodes are available: 6 Insufficient nvidia.com/gpu"},
        ],
        "logs_current": None,
        "logs_previous": None,
    },
    {
        "name": "audit-worker-5b6c7d8e9-qq2xr",
        "ready": "0/1",
        "status": "Pending",
        "restarts": 0,
        "events": [
            {"type": "Warning", "reason": "FailedScheduling", "message": "0/6 nodes are available: 6 node(s) didn't match node selector"},
        ],
        "logs_current": None,
        "logs_previous": None,
    },
    {
        "name": "hello-api-6f7d8c9b4-nnw5t",
        "ready": "1/1",
        "status": "Running",
        "restarts": 0,
        "events": [
            {"type": "Normal", "reason": "Scheduled", "message": "Successfully assigned default/hello-api-6f7d8c9b4-nnw5t to node-1"},
            {"type": "Normal", "reason": "Pulled", "message": 'Container image "ghcr.io/example/hello-api:1.0" already present on machine'},
            {"type": "Normal", "reason": "Created", "message": "Created container hello-api"},
            {"type": "Normal", "reason": "Started", "message": "Started container hello-api"},
        ],
        "logs_current": '{"level":"info","msg":"listening on :8080"}',
        "logs_previous": None,
    },
]


def _find_event(events, reason):
    for event in events:
        if event["reason"] == reason:
            return event
    return None


def classify_failure(scenario):
    """
    Classify one fixture scenario's failure mode and state a likely fix,
    using the same broad -> narrow -> deep reasoning as the chapter.
    """
    status = scenario["status"]

    # --- Step 1: the broad symptom (status) picks the failure_mode bucket ---
    if status in ("ImagePullBackOff", "ErrImagePull"):
        failure_mode = "image_pull_failure"
        failed_event = _find_event(scenario["events"], "Failed")
        message = failed_event["message"] if failed_event else ""
        if "denied" in message or "unauthorized" in message or "authorization" in message:
            likely_fix = (
                "Verify the image repository/tag actually exist, and that "
                "imagePullSecrets holds valid, non-expired credentials for "
                "this registry."
            )
        else:
            likely_fix = (
                "Check the image name and tag in the Pod spec for a typo, "
                "and confirm that exact tag was actually pushed to the registry."
            )
        return {"failure_mode": failure_mode, "likely_fix": likely_fix}

    if status == "CrashLoopBackOff":
        failure_mode = "crash_loop"
        # Step 3: prefer --previous-equivalent logs, exactly the chapter's lesson.
        log_text = scenario.get("logs_previous") or scenario.get("logs_current") or ""
        if "fatal" in log_text.lower() and "redis" in log_text.lower():
            likely_fix = (
                "The application failed at startup trying to connect to Redis "
                "(a DNS lookup failure on the configured host) -- check the "
                "ConfigMap/Secret value the app reads for that dependency's "
                "address for a malformed value, then roll the Deployment to "
                "pick up the corrected value."
            )
        elif log_text:
            likely_fix = (
                "Read the previous instance's log output for the specific "
                "fatal error, then check whether it traces back to application "
                "code or to a bad startup-time config/secret value."
            )
        else:
            likely_fix = (
                "No previous log output was available -- re-check once the "
                "container has crashed again, or inspect the container's "
                "startup dependencies (config, secrets, health checks) directly."
            )
        return {"failure_mode": failure_mode, "likely_fix": likely_fix}

    if status == "Pending":
        failure_mode = "pending_scheduling"
        scheduling_event = _find_event(scenario["events"], "FailedScheduling")
        message = scheduling_event["message"] if scheduling_event else ""
        if "Insufficient" in message:
            resource = message.split("Insufficient", 1)[1].strip()
            likely_fix = (
                f"Insufficient {resource} is available across the cluster's "
                "nodes for this Pod's resource requests -- either free up "
                "capacity, lower the request, or add nodes with that resource."
            )
        elif "node selector" in message or "affinity" in message:
            likely_fix = (
                "No node in the cluster carries the label this Pod's "
                "nodeSelector/affinity rule requires -- check the Pod spec's "
                "selector against the labels actually applied to nodes for a "
                "typo or a decommissioned node pool."
            )
        else:
            likely_fix = (
                "Check the FailedScheduling event message directly for the "
                "specific constraint (resources, node selector, or a taint) "
                "the scheduler couldn't satisfy."
            )
        return {"failure_mode": failure_mode, "likely_fix": likely_fix}

    # status == "Running" (or anything else not covered above)
    if status == "Running" and scenario["ready"].split("/")[0] == scenario["ready"].split("/")[1]:
        return {
            "failure_mode": "healthy",
            "likely_fix": "No action needed -- the Pod is Running with all containers Ready and no concerning events.",
        }

    return {
        "failure_mode": "unknown",
        "likely_fix": "Status did not match any known pattern -- inspect events and logs manually.",
    }


def print_diagnosis(scenario, diagnosis):
    print(f"=== Pod: {scenario['name']} ===")
    print(f"  STATUS: {scenario['status']}   READY: {scenario['ready']}   RESTARTS: {scenario['restarts']}")
    print(f"  Failure mode: {diagnosis['failure_mode']}")
    print(f"  Likely fix:   {diagnosis['likely_fix']}")
    print()


def main():
    for scenario in SCENARIOS:
        diagnosis = classify_failure(scenario)
        print_diagnosis(scenario, diagnosis)


if __name__ == "__main__":
    main()
