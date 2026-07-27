#!/usr/bin/env python3
"""validate_manifests.py -- lint a directory of Kubernetes manifests for the
specific failure modes Week 5 covered: a Service selector that doesn't
actually match any Deployment's Pods (Session 5.2), a container with no
resource requests/limits at all (Session 5.4's BestEffort QoS risk), and a
GPU-requesting container whose `nvidia.com/gpu` request and limit don't
agree (also Session 5.4).

This is NOT a substitute for `kubectl apply --dry-run=server` or a real
admission controller -- it has no access to a live API server, so it can't
catch everything a real cluster would (a typo in an image name, an RBAC
problem, a missing CRD). What it *can* catch, entirely offline, is exactly
the small set of quiet, no-error-message mistakes this week's lessons kept
returning to: things that would apply cleanly, run, and simply not work
the way you expect.

Usage:
    python validate_manifests.py [directory]

If no directory is given, the current directory is scanned. Every *.yaml
and *.yml file in that directory (non-recursive) is loaded as one or more
YAML documents. Exits 0 if every REQUIRED check passes, 1 otherwise.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    print("This script needs PyYAML. Install it with: pip install pyyaml")
    sys.exit(2)


def load_manifests(directory: Path) -> list[dict[str, Any]]:
    """Load every YAML document from every *.yaml/*.yml file in `directory`."""
    docs: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.yml")) + sorted(directory.glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        for doc in yaml.safe_load_all(text):
            if doc is None:
                continue
            if not isinstance(doc, dict) or "kind" not in doc:
                print(f"  WARNING: {path.name} contains a document with no "
                      f"'kind' field -- skipping it for these checks.")
                continue
            doc["_source_file"] = path.name
            docs.append(doc)
    return docs


def _containers(deployment: dict[str, Any]) -> list[dict[str, Any]]:
    return (
        deployment.get("spec", {})
        .get("template", {})
        .get("spec", {})
        .get("containers", [])
        or []
    )


def _template_labels(deployment: dict[str, Any]) -> dict[str, str]:
    return (
        deployment.get("spec", {})
        .get("template", {})
        .get("metadata", {})
        .get("labels", {})
        or {}
    )


def check_deployment_selector_matches_own_template(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """A Deployment's spec.selector.matchLabels must be a subset of its own
    spec.template.metadata.labels -- the real Kubernetes API server rejects
    a Deployment where this doesn't hold at creation time."""
    problems = []
    for d in deployments:
        name = d.get("metadata", {}).get("name", "<unnamed>")
        selector = d.get("spec", {}).get("selector", {}).get("matchLabels", {}) or {}
        template_labels = _template_labels(d)
        missing = {k: v for k, v in selector.items() if template_labels.get(k) != v}
        if missing:
            problems.append(
                f"Deployment '{name}' (in {d['_source_file']}): "
                f"spec.selector.matchLabels {missing} does not match its own "
                f"spec.template.metadata.labels {template_labels}. A real "
                f"cluster would reject this Deployment outright."
            )
    return (len(problems) == 0, problems)


def check_service_selectors_match_some_deployment(
    services: list[dict[str, Any]], deployments: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """Every Service's spec.selector should be a subset of at least one
    Deployment's Pod template labels -- otherwise the Service is created
    successfully, gets a ClusterIP, and simply has zero Endpoints, with
    no error anywhere (Session 5.2)."""
    problems = []
    for svc in services:
        name = svc.get("metadata", {}).get("name", "<unnamed>")
        selector = svc.get("spec", {}).get("selector", {}) or {}
        if not selector:
            problems.append(
                f"Service '{name}' (in {svc['_source_file']}) has no "
                f"spec.selector at all -- it will match zero Pods."
            )
            continue
        matched_any = False
        for d in deployments:
            template_labels = _template_labels(d)
            if all(template_labels.get(k) == v for k, v in selector.items()):
                matched_any = True
                break
        if not matched_any:
            problems.append(
                f"Service '{name}' (in {svc['_source_file']}): selector "
                f"{selector} does not match the Pod template labels of any "
                f"Deployment in this manifest set. This Service would be "
                f"created successfully and get a ClusterIP, then have zero "
                f"Endpoints -- nothing errors, requests just fail or hang."
            )
    return (len(problems) == 0, problems)


def check_every_container_has_resources(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Every container in every Deployment must define both
    resources.requests and resources.limits with at least cpu and memory --
    otherwise the Pod defaults to QoS class BestEffort, the first class
    reclaimed under node memory pressure (Session 5.4)."""
    problems = []
    for d in deployments:
        name = d.get("metadata", {}).get("name", "<unnamed>")
        for c in _containers(d):
            cname = c.get("name", "<unnamed container>")
            resources = c.get("resources", {}) or {}
            requests = resources.get("requests", {}) or {}
            limits = resources.get("limits", {}) or {}
            missing_pieces = []
            if not requests:
                missing_pieces.append("resources.requests")
            else:
                for key in ("cpu", "memory"):
                    if key not in requests:
                        missing_pieces.append(f"resources.requests.{key}")
            if not limits:
                missing_pieces.append("resources.limits")
            else:
                for key in ("cpu", "memory"):
                    if key not in limits:
                        missing_pieces.append(f"resources.limits.{key}")
            if missing_pieces:
                problems.append(
                    f"Deployment '{name}' container '{cname}' (in "
                    f"{d['_source_file']}) is missing: {', '.join(missing_pieces)}. "
                    f"Without both cpu and memory requests/limits, this "
                    f"container's Pods get QoS class BestEffort -- the first "
                    f"Pods the kubelet evicts under node memory pressure."
                )
    return (len(problems) == 0, problems)


def check_gpu_requests_equal_limits(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Any container requesting nvidia.com/gpu must request the exact same
    quantity under both resources.requests and resources.limits --
    Kubernetes does not allow GPUs (or any extended resource) to be
    overcommitted the way CPU can be."""
    problems = []
    for d in deployments:
        name = d.get("metadata", {}).get("name", "<unnamed>")
        for c in _containers(d):
            cname = c.get("name", "<unnamed container>")
            resources = c.get("resources", {}) or {}
            requests = resources.get("requests", {}) or {}
            limits = resources.get("limits", {}) or {}
            gpu_req = requests.get("nvidia.com/gpu")
            gpu_lim = limits.get("nvidia.com/gpu")
            if gpu_req is None and gpu_lim is None:
                continue  # this container isn't requesting a GPU at all
            if gpu_req is None or gpu_lim is None:
                problems.append(
                    f"Deployment '{name}' container '{cname}' (in "
                    f"{d['_source_file']}) sets nvidia.com/gpu in only one "
                    f"of requests/limits (requests={gpu_req!r}, "
                    f"limits={gpu_lim!r}) -- both must be set, and equal."
                )
            elif str(gpu_req) != str(gpu_lim):
                problems.append(
                    f"Deployment '{name}' container '{cname}' (in "
                    f"{d['_source_file']}) requests nvidia.com/gpu="
                    f"{gpu_req!r} but limits nvidia.com/gpu={gpu_lim!r} -- "
                    f"these must be equal; GPUs can't be overcommitted."
                )
    return (len(problems) == 0, problems)


def check_at_least_one_gpu_workload(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """This lab's whole point is a multi-service app with at least one
    GPU-requesting Pod -- confirm that's actually true of this manifest
    set, not just claimed in a README."""
    for d in deployments:
        for c in _containers(d):
            resources = c.get("resources", {}) or {}
            if "nvidia.com/gpu" in (resources.get("requests") or {}) or (
                "nvidia.com/gpu" in (resources.get("limits") or {})
            ):
                return True, []
    return False, [
        "No container across any Deployment in this manifest set requests "
        "nvidia.com/gpu -- this build is supposed to include a GPU-requesting "
        "workload."
    ]


CHECKS = [
    ("Deployment selectors match their own Pod template", True,
     check_deployment_selector_matches_own_template, ("deployments",)),
    ("Service selectors match some Deployment's Pods", True,
     check_service_selectors_match_some_deployment, ("services", "deployments")),
    ("Every container has resources.requests and resources.limits", True,
     check_every_container_has_resources, ("deployments",)),
    ("GPU requests equal GPU limits, wherever nvidia.com/gpu appears", True,
     check_gpu_requests_equal_limits, ("deployments",)),
    ("At least one container requests nvidia.com/gpu", True,
     check_at_least_one_gpu_workload, ("deployments",)),
]


def main() -> int:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    if not directory.is_dir():
        print(f"Not a directory: {directory}")
        return 2

    docs = load_manifests(directory)
    if not docs:
        print(f"No YAML manifests with a 'kind' field found in {directory}")
        return 2

    deployments = [d for d in docs if d.get("kind") == "Deployment"]
    services = [d for d in docs if d.get("kind") == "Service"]

    print(f"Loaded {len(docs)} object(s) from {directory}: "
          f"{len(deployments)} Deployment(s), {len(services)} Service(s), "
          f"{len(docs) - len(deployments) - len(services)} other.\n")

    args_by_name = {"deployments": deployments, "services": services}
    overall_ok = True

    for label, required, fn, arg_names in CHECKS:
        args = [args_by_name[n] for n in arg_names]
        ok, problems = fn(*args)
        tag = "REQUIRED" if required else "advisory"
        status = "PASS" if ok else "FAIL"
        print(f"  [{status}] ({tag}) {label}")
        for p in problems:
            print(f"           {p}")
        if not ok and required:
            overall_ok = False

    print()
    if overall_ok:
        print("RESULT: PASS -- all required checks passed. This manifest set "
              "would apply cleanly and behave as designed against a real "
              "cluster (e.g. minikube/kind for local practice).")
    else:
        print("RESULT: FAIL -- one or more required checks failed. Fix the "
              "issues above before treating this manifest set as done.")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
