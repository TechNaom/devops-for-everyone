# Solution: Multi-Tenant GPU Cluster Network Isolation

## The four placeholders that repeat across `team-vision` and `team-nlp`

Both tenant namespaces need the **exact same** `allow-egress-to-registry`
and `allow-ingress-from-monitoring` values, because both policies describe
*shared services that don't change per tenant* — the registry's namespace
label (`role: shared-registry`), the registry's Pod label (`app:
registry`), its port (`443`), monitoring's namespace label (`role:
monitoring`), Prometheus's Pod label (`app: prometheus`), and its scrape
port (`9100`) are all properties of the *destination or source*, not of
the tenant namespace the policy happens to live in. This is the answer to
the project's built-in trap: it's correct, not lazy, for these six values
to be identical in both namespaces — what's namespace-specific is *where*
the policy is applied (`metadata.namespace`), not what it points at.

## The one place values genuinely differ: `model-registry`'s allow rule

`allow-ingress-from-tenants` in `model-registry` needs **two separate**
`namespaceSelector` entries — `tenant: vision` and `tenant: nlp` — as two
items in the same `from` list, not combined into one. This is the crux of
Requirement 1 vs. Requirement 2 coexisting: two entries in one `from` list
are OR'd (either namespace's Pods get in), while combining a
`namespaceSelector` and `podSelector` *inside a single* `from` entry — like
the Core exercise's rule — is an AND (both conditions on the same caller).
Using OR here is exactly what lets `model-registry` admit **both** tenants
independently, without those two `namespaceSelector` clauses ever
implying tenants can reach each other — there is no rule anywhere in this
suite whose `from`/`to` names both `team-vision` and `team-nlp` as
communicating parties with each other, only ones naming each of them
separately alongside `model-registry` or `monitoring`.

## Why Requirement 1 actually holds, and where to check it

Requirement 1 ("`team-vision` and `team-nlp` must never reach each other")
isn't enforced by any single rule — it holds *by omission*: `deny-all-
ingress` and `deny-all-egress` in each tenant namespace establish
default-deny for both directions, and neither tenant namespace's `from`/`to`
clauses anywhere in this file mention the other tenant namespace's label
(`tenant: vision` or `tenant: nlp`) as an allowed peer. The way to verify
this isn't "find the rule that blocks it" — there isn't one — it's
confirming that **no allow-rule in either tenant namespace's `ingress` or
`egress` list references the other tenant's namespace label at all.**
That's the entire meaning of default-deny: absence of an explicit allow
*is* the block.

## Why the DNS-egress rule has to exist before anything else works

`allow-dns-egress` isn't optional scaffolding — without it, `deny-all-
egress`'s baseline blocks a Pod from resolving *any* name, including the
registry Service's own DNS name, before it can even attempt the
IP-level connection the `allow-egress-to-registry` rule would otherwise
permit. This is a very common real-world NetworkPolicy mistake: teams
write a correct default-deny-egress baseline, add narrowly-scoped allow
rules for the traffic they actually care about, and then get paged because
DNS itself silently stopped resolving — because nobody explicitly allowed
egress to CoreDNS in `kube-system` on port 53. Any default-deny-egress
posture needs this rule (or an equivalent one matching your cluster's
actual CoreDNS location) as a near-mandatory first addition, not an
afterthought.

## Verifying this manifest

This file was checked for syntactic and semantic correctness by careful
review against the Kubernetes NetworkPolicy API schema — correct `from`/
`to` list nesting (single entries combining selectors with AND, separate
entries expressing OR), label values matching what `namespaces.yaml` and
`shared-workloads.yaml` actually define — and with:

```bash
python -c "import yaml; list(yaml.safe_load_all(open('network-policies-solution.yaml')))"
```

which confirms it parses as valid YAML (13 documents). It was **not**
applied against a live cluster as part of producing this solution — no
cluster is provisioned in this environment. If you have access to a local
cluster running a NetworkPolicy-capable CNI (Calico or Cilium), deploying
this suite and testing all four requirements directly — including the
negative ones (`team-vision` really can't reach `team-nlp`) — is the best
way to confirm the behavior described above.
