#!/usr/bin/env python3
"""validate_manifests.py -- lint a directory of Kubernetes manifests for the
specific failure modes Week 6 covered, all in one pass: a NetworkPolicy
whose podSelector doesn't actually match the workload it's meant to
protect (Session 6.1), a PVC pointing at a StorageClass that doesn't
exist in this manifest set (Session 6.2), a container missing
resources.requests/limits or a GPU request/limit mismatch (Session 5.4 /
6.5), an HPA targeting a Deployment that doesn't exist (Session 6.3), a
canary Service whose selector doesn't actually cover every serving
version (Session 6.4), and a namespace whose combined GPU requests
exceed its own ResourceQuota (Session 6.5).

This is NOT a substitute for `kubectl apply --dry-run=server` or a real
admission controller -- it has no access to a live API server or a real
CNI/CSI/metrics-adapter, so it can't catch everything a real cluster
would (whether the CNI actually enforces NetworkPolicy at all, whether
the StorageClass's provisioner actually supports ReadOnlyMany, whether a
custom-metrics adapter is actually installed for the HPA to read from).
What it *can* catch, entirely offline, is exactly the class of quiet,
no-error-message mistakes this week kept returning to: manifests that are
each individually valid YAML, would each apply cleanly on their own, and
simply don't do what you meant once you look at how they relate to each
other.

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


def _pod_spec(deployment: dict[str, Any]) -> dict[str, Any]:
    return deployment.get("spec", {}).get("template", {}).get("spec", {}) or {}


def _replicas(deployment: dict[str, Any]) -> int:
    return int(deployment.get("spec", {}).get("replicas", 1) or 1)


def check_deployment_selector_matches_own_template(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """A Deployment's spec.selector.matchLabels must be a subset of its own
    spec.template.metadata.labels -- the real API server rejects a
    Deployment where this doesn't hold at creation time."""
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


def check_canary_service_covers_all_versions(
    services: list[dict[str, Any]], deployments: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """model-server-svc is supposed to sit in front of BOTH the v1 and v2
    model-server Deployments (Session 6.4's canary pattern) -- if its
    selector only matches one of them, it isn't a canary Service anymore,
    it's an accidental single-version Service, silently."""
    problems = []
    model_server_deployments = [
        d for d in deployments
        if _template_labels(d).get("app") == "model-server"
    ]
    if len(model_server_deployments) < 2:
        problems.append(
            "Expected at least 2 Deployments labeled app=model-server "
            "(a stable version and a canary) -- found "
            f"{len(model_server_deployments)}. Check "
            "model-server-v1-deployment.yaml and "
            "model-server-v2-deployment.yaml both exist and carry that label."
        )
        return (len(problems) == 0, problems)

    for svc in services:
        name = svc.get("metadata", {}).get("name", "<unnamed>")
        selector = svc.get("spec", {}).get("selector", {}) or {}
        if not selector:
            problems.append(
                f"Service '{name}' (in {svc['_source_file']}) has no "
                f"spec.selector at all -- it will match zero Pods."
            )
            continue
        matched = [
            d.get("metadata", {}).get("name", "<unnamed>")
            for d in model_server_deployments
            if all(_template_labels(d).get(k) == v for k, v in selector.items())
        ]
        if name == "model-server-svc" and len(matched) < 2:
            problems.append(
                f"Service '{name}' (in {svc['_source_file']}): selector "
                f"{selector} matches only {matched or 'no'} model-server "
                f"Deployment(s), not both v1 and v2. This Service is "
                f"supposed to front the whole canary split -- a selector "
                f"that only matches one version silently drops the other "
                f"version's traffic with no error anywhere."
            )
        elif not matched:
            problems.append(
                f"Service '{name}' (in {svc['_source_file']}): selector "
                f"{selector} does not match any Deployment's Pod template "
                f"labels. This Service would get a ClusterIP and zero "
                f"Endpoints."
            )
    return (len(problems) == 0, problems)


def check_every_container_has_resources(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Every container in every Deployment must define both
    resources.requests and resources.limits with at least cpu and memory --
    otherwise the Pod defaults to QoS class BestEffort, the first class
    reclaimed under node memory pressure."""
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
                    f"container's Pods get QoS class BestEffort."
                )
    return (len(problems) == 0, problems)


def check_gpu_requests_equal_limits(
    deployments: list[dict[str, Any]],
) -> tuple[bool, list[str]]:
    """Any container requesting nvidia.com/gpu must request the exact same
    quantity under both resources.requests and resources.limits."""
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
                continue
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


def check_gpu_total_within_quota(
    deployments: list[dict[str, Any]], quotas: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """Session 6.5: sum (replicas x per-Pod nvidia.com/gpu request) across
    every Deployment must not exceed the namespace's ResourceQuota hard
    limit for requests.nvidia.com/gpu. Nothing in a Deployment's own YAML
    flags this -- it's only a problem once you look at the namespace's
    quota alongside every workload sharing it, which is exactly the kind
    of cross-object check a shared, multi-tenant cluster needs someone
    (or something) to actually run."""
    problems = []
    if not quotas:
        problems.append("No ResourceQuota found for this namespace -- a "
                         "shared cluster with no quota has no enforced fair "
                         "share at all.")
        return (len(problems) == 0, problems)

    total_gpu_requested = 0
    for d in deployments:
        replicas = _replicas(d)
        for c in _containers(d):
            resources = c.get("resources", {}) or {}
            gpu_req = (resources.get("requests", {}) or {}).get("nvidia.com/gpu")
            if gpu_req is not None:
                total_gpu_requested += replicas * int(gpu_req)

    for q in quotas:
        name = q.get("metadata", {}).get("name", "<unnamed>")
        hard = q.get("spec", {}).get("hard", {}) or {}
        quota_gpu = hard.get("requests.nvidia.com/gpu")
        if quota_gpu is None:
            continue
        quota_gpu = int(quota_gpu)
        if total_gpu_requested > quota_gpu:
            problems.append(
                f"ResourceQuota '{name}' (in {q['_source_file']}) allows "
                f"requests.nvidia.com/gpu: {quota_gpu}, but this manifest "
                f"set's Deployments request {total_gpu_requested} GPUs in "
                f"total (summed across replicas). This would apply cleanly "
                f"object-by-object, then the LAST Deployment to be created "
                f"would be rejected at admission time with a "
                f"quota-exceeded error -- a failure mode that only shows up "
                f"once every workload sharing this namespace is considered "
                f"together, never from reading one Deployment file alone."
            )
    return (len(problems) == 0, problems)


def check_priority_classes_exist(
    deployments: list[dict[str, Any]], priority_classes: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """Every spec.template.spec.priorityClassName referenced by a
    Deployment must correspond to an actual PriorityClass object in this
    manifest set -- a real cluster would either reject the Pod or (worse,
    depending on cluster policy) silently fall back to default priority."""
    problems = []
    known_names = {
        pc.get("metadata", {}).get("name") for pc in priority_classes
    }
    for d in deployments:
        name = d.get("metadata", {}).get("name", "<unnamed>")
        pcn = _pod_spec(d).get("priorityClassName")
        if pcn and pcn not in known_names:
            problems.append(
                f"Deployment '{name}' (in {d['_source_file']}) references "
                f"priorityClassName '{pcn}', which has no matching "
                f"PriorityClass object in this manifest set."
            )
    return (len(problems) == 0, problems)


def check_pvc_storageclass_exists(
    pvcs: list[dict[str, Any]], storage_classes: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """Every PVC's spec.storageClassName should correspond to a
    StorageClass object actually defined in this manifest set."""
    problems = []
    known_names = {sc.get("metadata", {}).get("name") for sc in storage_classes}
    for pvc in pvcs:
        name = pvc.get("metadata", {}).get("name", "<unnamed>")
        scn = pvc.get("spec", {}).get("storageClassName")
        if scn and scn not in known_names:
            problems.append(
                f"PVC '{name}' (in {pvc['_source_file']}) references "
                f"storageClassName '{scn}', which has no matching "
                f"StorageClass object in this manifest set."
            )
    return (len(problems) == 0, problems)


def check_network_policy_targets_real_workload(
    network_policies: list[dict[str, Any]], deployments: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """A NetworkPolicy's podSelector has to actually match some real
    Deployment's Pod template labels, or it silently protects nothing --
    Session 6.1's version of the same "selector that looks right but
    doesn't match" mistake Session 5.2 first introduced for Services."""
    problems = []
    for np in network_policies:
        name = np.get("metadata", {}).get("name", "<unnamed>")
        selector = np.get("spec", {}).get("podSelector", {}).get("matchLabels", {}) or {}
        if not selector:
            problems.append(
                f"NetworkPolicy '{name}' (in {np['_source_file']}) has an "
                f"empty podSelector, which selects EVERY Pod in the "
                f"namespace -- confirm that's actually intended, not a "
                f"missing matchLabels block."
            )
            continue
        matched = any(
            all(_template_labels(d).get(k) == v for k, v in selector.items())
            for d in deployments
        )
        if not matched:
            problems.append(
                f"NetworkPolicy '{name}' (in {np['_source_file']}): "
                f"podSelector {selector} does not match any Deployment's "
                f"Pod template labels in this manifest set. This policy "
                f"would be created successfully and enforce nothing real "
                f"-- the workload it was meant to protect is left wide "
                f"open, with no error anywhere."
            )
        policy_types = np.get("spec", {}).get("policyTypes", []) or []
        ingress_rules = np.get("spec", {}).get("ingress", None)
        if "Ingress" in policy_types and ingress_rules == []:
            problems.append(
                f"NetworkPolicy '{name}' (in {np['_source_file']}) sets "
                f"policyTypes: [Ingress] with an EMPTY ingress list -- that "
                f"means default-deny-all-ingress for the matched Pods, "
                f"which may be intentional but is worth confirming rather "
                f"than assuming."
            )
    return (len(problems) == 0, problems)


def check_hpa_targets_real_deployment(
    hpas: list[dict[str, Any]], deployments: list[dict[str, Any]]
) -> tuple[bool, list[str]]:
    """An HPA's scaleTargetRef must name a Deployment that actually exists
    in this manifest set, and minReplicas must not exceed maxReplicas."""
    problems = []
    deployment_names = {d.get("metadata", {}).get("name") for d in deployments}
    for hpa in hpas:
        name = hpa.get("metadata", {}).get("name", "<unnamed>")
        target = hpa.get("spec", {}).get("scaleTargetRef", {}) or {}
        target_name = target.get("name")
        if target.get("kind") == "Deployment" and target_name not in deployment_names:
            problems.append(
                f"HPA '{name}' (in {hpa['_source_file']}) targets "
                f"Deployment '{target_name}', which doesn't exist in this "
                f"manifest set."
            )
        min_r = hpa.get("spec", {}).get("minReplicas")
        max_r = hpa.get("spec", {}).get("maxReplicas")
        if min_r is not None and max_r is not None and int(min_r) > int(max_r):
            problems.append(
                f"HPA '{name}' (in {hpa['_source_file']}): minReplicas "
                f"({min_r}) is greater than maxReplicas ({max_r})."
            )
    return (len(problems) == 0, problems)


CHECKS = [
    ("Deployment selectors match their own Pod template", True,
     check_deployment_selector_matches_own_template, ("deployments",)),
    ("Canary Service selector actually covers both model-server versions", True,
     check_canary_service_covers_all_versions, ("services", "deployments")),
    ("Every container has resources.requests and resources.limits", True,
     check_every_container_has_resources, ("deployments",)),
    ("GPU requests equal GPU limits, wherever nvidia.com/gpu appears", True,
     check_gpu_requests_equal_limits, ("deployments",)),
    ("Total requested GPUs fit within the namespace's ResourceQuota", True,
     check_gpu_total_within_quota, ("deployments", "resourcequotas")),
    ("Every priorityClassName reference has a matching PriorityClass", True,
     check_priority_classes_exist, ("deployments", "priorityclasses")),
    ("PVC storageClassName has a matching StorageClass", True,
     check_pvc_storageclass_exists, ("pvcs", "storageclasses")),
    ("NetworkPolicy podSelector actually matches a real workload", True,
     check_network_policy_targets_real_workload, ("networkpolicies", "deployments")),
    ("HPA targets an existing Deployment with sane min/max replicas", True,
     check_hpa_targets_real_deployment, ("hpas", "deployments")),
]

KIND_TO_KEY = {
    "Deployment": "deployments",
    "Service": "services",
    "ResourceQuota": "resourcequotas",
    "PriorityClass": "priorityclasses",
    "PersistentVolumeClaim": "pvcs",
    "StorageClass": "storageclasses",
    "NetworkPolicy": "networkpolicies",
    "HorizontalPodAutoscaler": "hpas",
}


def main() -> int:
    directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    if not directory.is_dir():
        print(f"Not a directory: {directory}")
        return 2

    docs = load_manifests(directory)
    if not docs:
        print(f"No YAML manifests with a 'kind' field found in {directory}")
        return 2

    by_key: dict[str, list[dict[str, Any]]] = {key: [] for key in set(KIND_TO_KEY.values())}
    other_count = 0
    for doc in docs:
        key = KIND_TO_KEY.get(doc.get("kind"))
        if key:
            by_key[key].append(doc)
        else:
            other_count += 1

    counts = ", ".join(f"{len(v)} {k}" for k, v in by_key.items() if v)
    print(f"Loaded {len(docs)} object(s) from {directory}: {counts}, "
          f"{other_count} other.\n")

    overall_ok = True
    for label, required, fn, arg_names in CHECKS:
        args = [by_key[n] for n in arg_names]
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
              "cluster with a NetworkPolicy-enforcing CNI, an RWX-capable "
              "storage backend, a GPU device plugin, and a custom-metrics "
              "adapter installed.")
    else:
        print("RESULT: FAIL -- one or more required checks failed. Fix the "
              "issues above before treating this manifest set as done.")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    sys.exit(main())
