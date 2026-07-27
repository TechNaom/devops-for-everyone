# Project Scenario: Multi-Tenant GPU Cluster Network Isolation

## The cluster

A shared GPU cluster serves two independent teams, plus two shared
platform services, laid out as four namespaces:

| Namespace | Label | Who/what runs here |
|---|---|---|
| `team-vision` | `tenant: vision` | Team Vision's model-training and model-serving Pods. |
| `team-nlp` | `tenant: nlp` | Team NLP's model-training and model-serving Pods. |
| `model-registry` | `role: shared-registry` | A shared model-artifact registry (label `app: registry`), listening on port `443`, that **both** teams are allowed to pull artifacts from. |
| `monitoring` | `role: monitoring` | A cluster-wide Prometheus deployment (label `app: prometheus`) that scrapes a `/metrics` endpoint on port `9100` from every workload Pod in every tenant namespace. |

## The requirement, stated precisely

1. **No direct tenant-to-tenant traffic, ever.** A Pod in `team-vision`
   must never be able to reach a Pod in `team-nlp`, and vice versa —
   these teams share hardware, not trust.
2. **Both tenants may reach the shared registry, on port 443 only.**
   Pods in `team-vision` and `team-nlp` may call `model-registry`'s
   `app: registry` Pods on port 443. Nothing else in `model-registry`
   (if anything else were ever added there) should be reachable this way.
3. **Monitoring may scrape every tenant, on port 9100 only.**
   `monitoring`'s `app: prometheus` Pods may reach *any* Pod in
   `team-vision` or `team-nlp` on port 9100, specifically, and nothing
   else.
4. **Everything not explicitly listed above is denied.** Each tenant
   namespace's baseline is default-deny; the three rules above are the
   *complete* allow-list, not additions to some other implicit access.

## Why this is harder than the Core exercise

The Core exercise had one allowed caller, one protected workload, one
namespace pair. This project has **two tenants that must never reach each
other**, **one shared destination both tenants are allowed to reach without
being allowed to reach each other**, and **one cross-cutting caller
(monitoring) that must reach into every tenant namespace on a port neither
tenant-to-registry rule uses.** That's three genuinely different traffic
shapes layered into the same namespace, and it's easy to write a policy
that's individually correct but that, combined with the others, accidentally
reopens exactly the tenant-to-tenant path Requirement 1 forbids.

## What to build

A complete NetworkPolicy manifest set — one (or more) `deny-all-ingress`
policy per tenant namespace, plus narrowly-scoped allow-policies
implementing Requirements 2 and 3 — such that all four requirements above
hold simultaneously. Full instructions, starter file, and file list are in
this project's `index.html` page.
