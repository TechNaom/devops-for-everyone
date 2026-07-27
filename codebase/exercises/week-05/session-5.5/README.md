# Exercise: Pod Diagnostic Classifier

**Session 5.5 — Debugging a Broken Deployment (Core path)**

## The task

There's no live cluster in this environment, so this exercise simulates the
evidence a real debugging session would gather, rather than the cluster
itself: five fixture "Pods," each shaped exactly like the real output of
`kubectl get pods`, `kubectl describe pod`, and `kubectl logs` for a genuine
Kubernetes failure mode (or, in one case, a genuinely healthy Pod, as a
control).

Your job is to write `classify_failure(scenario)` — a function that applies
the *exact same reasoning* the chapter's worked scenario used, to fixture
data instead of a live terminal:

1. Look at the Pod's `status` first (the broad symptom).
2. Look at its `events` next (Kubernetes' own explanation, the narrow-down
   step) to find the specific cause.
3. For a crash loop specifically, prefer `logs_previous` over `logs_current`
   when it's available — the `--previous` lesson from the chapter, applied
   to fixture strings instead of a real `--previous` flag.

The function returns a `failure_mode` label and a one-sentence `likely_fix`
that's specific to the actual evidence in that scenario, not a generic
guess.

This is a genuine simplification — no cluster, no network, no real
`kubectl` — but the reasoning is identical to what you'd do against a real
broken Deployment, which is the entire point of the chapter.

## Files

- `classify_failure.py` — starter script with five fixture scenarios
  already defined, and `TODO`s marking exactly what you need to fill in.
- `../../solutions/week-05/session-5.5/classify_failure.py` — full
  reference implementation, once you've made a genuine attempt.

## Running it

```bash
python classify_failure.py
```

It classifies all five fixture Pods and prints each one's failure mode and
likely fix.

## The five scenarios, and what they're testing

| Pod | Status | What it's testing |
|---|---|---|
| `billing-svc-...` | `ImagePullBackOff` | Reading an image-pull-denied event and distinguishing "auth/repo problem" from other failure modes |
| `reco-api-...` | `CrashLoopBackOff` | Preferring `logs_previous` over an empty `logs_current` — this chapter's `--previous` lesson |
| `gpu-trainer-...` | `Pending` | A `FailedScheduling` event citing insufficient GPU resources — a Week 5.4 scheduling callback |
| `audit-worker-...` | `Pending` | A `FailedScheduling` event citing a node-selector mismatch — a different `Pending` cause than the row above, same `failure_mode` label |
| `hello-api-...` | `Running` | The healthy control case — confirm your classifier doesn't flag a genuinely fine Pod as broken |

## TODOs in `classify_failure.py`

1. `classify_failure(scenario)` — the entire exercise. Inspect
   `scenario["status"]` to pick one of the four `failure_mode` labels
   (`image_pull_failure`, `crash_loop`, `pending_scheduling`, `healthy`),
   then use `scenario["events"]` (and, for crash loops,
   `scenario["logs_previous"]` or `scenario["logs_current"]`) to write a
   `likely_fix` sentence that's specific to that scenario's actual evidence.

## Expected output shape (first scenario)

```
=== Pod: billing-svc-7c9d8f6b7-2kxqp ===
  STATUS: ImagePullBackOff   READY: 0/1   RESTARTS: 0
  Failure mode: image_pull_failure
  Likely fix:   Verify the image repository/tag exist and that imagePullSecrets holds valid registry credentials.
```

Your exact wording doesn't need to match — what matters is the correct
`failure_mode` label for all five scenarios, and a `likely_fix` that
actually references the specific evidence in that scenario (which dependency
failed, which resource was insufficient, etc.) rather than one generic
sentence copy-pasted five times.

## Checking your work

There's no automated grader for this exercise. Run your script against all
five fixtures, confirm each `failure_mode` label matches the table above,
and confirm your `likely_fix` text actually reflects the specific event/log
evidence in that scenario — then compare against
`../../solutions/week-05/session-5.5/classify_failure.py`.
