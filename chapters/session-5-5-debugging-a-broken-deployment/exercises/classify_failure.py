#!/usr/bin/env python3
"""
Session 5.5 Exercise -- Pod Diagnostic Classifier (starter).

This chapter's whole point is that "get pods -> describe pod -> logs" is a
deliberate, ordered process, not a random grab-bag of commands. This script
gives you a handful of SIMULATED Kubernetes diagnostic scenarios -- fixture
data shaped exactly like real `kubectl get pods` / `kubectl describe pod` /
`kubectl logs` output -- and your job is to write the function that a human
would apply that same reasoning through: look at the status, then the
events, then the logs, and decide (a) which failure mode this is, and
(b) what the likely fix is.

Standard library only. No cluster, no network calls -- just run:

    python classify_failure.py

Fill in the TODOs below.
"""

# ---------------------------------------------------------------------------
# Fixture data: simulated kubectl output for five different Pods.
# Each scenario mimics the real shape of `kubectl get pods` (status/ready/
# restarts), `kubectl describe pod` (the Events list), and `kubectl logs`
# (current and --previous), the same three sources of evidence the chapter's
# worked scenario used, in the same order.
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


def classify_failure(scenario):
    """
    TODO: Given one scenario dict (see SCENARIOS above for the shape),
    return a dict describing the diagnosis:

        {
            "failure_mode": <str>,   # one of the labels below
            "likely_fix": <str>,     # one sentence, specific to the evidence
        }

    Use "failure_mode" labels exactly as follows:
      - "image_pull_failure"   -- STATUS is ImagePullBackOff / ErrImagePull
      - "crash_loop"           -- STATUS is CrashLoopBackOff
      - "pending_scheduling"   -- STATUS is Pending (a FailedScheduling event)
      - "healthy"              -- STATUS is Running and READY shows all
                                   containers ready, with no concerning events

    This is the same reasoning the chapter's worked scenario used, applied
    generically:

    1. Look at `scenario["status"]` first (the broad symptom) -- this alone
       tells you which of the four buckets above you're in.
    2. Then look at `scenario["events"]` (the narrow-down step) -- find the
       most relevant Warning event and use its "message" text to make the
       "likely_fix" specific rather than generic. For example, a
       FailedScheduling message naming "Insufficient nvidia.com/gpu" points
       at a different fix than one naming "didn't match node selector",
       even though both produce the same "pending_scheduling" failure_mode.
    3. For "crash_loop" specifically, prefer `scenario["logs_previous"]` over
       `scenario["logs_current"]` if `logs_previous` is not None -- exactly
       the `--previous` lesson from the chapter. Use whichever log text is
       available to make the fix specific (e.g. name the actual dependency
       that failed to connect, if the log text says so).

    Don't overthink "generic" language -- a fix like "insufficient GPU
    resources are available in the cluster; either free up capacity or add
    GPU nodes" is exactly the specificity level expected.
    """
    # TODO: implement the classification logic described above
    raise NotImplementedError("classify_failure is not implemented yet")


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
