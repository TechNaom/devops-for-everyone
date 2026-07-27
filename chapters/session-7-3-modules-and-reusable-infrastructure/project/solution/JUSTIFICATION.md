# Justification: The `gpu-node-pool` Module's Variable Interface

This is a reference example of the written justification the project asks
for -- one paragraph per variable-vs-convention decision, explaining *why*,
not just *what*. Yours doesn't need to match this one; it needs to show the
same kind of reasoning applied to your own choices.

## Why these five things are variables

- **`team_name` (required, no default).** Every call site is a different
  team, and there is no universal "right" team name -- forcing a caller to
  set it explicitly is the entire point, not friction to remove. It also
  feeds directly into the tag schema and naming pattern below, so getting
  it right at the call site matters.
- **`gpu_type` (required, no default, validated against `["a100", "h100",
  "l4"]`).** Different workloads genuinely need different GPU SKUs --
  research needs `a100`, the largest fine-tuning jobs need `h100`,
  cost-sensitive batch inference is fine on `l4`. A default here would be
  wrong for at least two of the three teams calling this module today.
  The `allowed_values` validation exists because a typo'd GPU type
  (`"a100"` vs `"A100"` vs `"a-100"`) should fail at `terraform plan`,
  not surface as a cryptic "no such instance type" error from the cloud
  provider three steps later.
- **`gpu_count` (required, no default, validated `1..64`).** Capacity need
  is inherently per-team, per-workload, and changes over time -- there is
  no sane universal number. The `1..64` bound isn't arbitrary: it rejects
  an obviously-wrong `gpu_count = 0` (a pool with no GPUs isn't a GPU
  pool) and a `gpu_count` large enough to almost certainly indicate a
  typo or a misunderstanding of the org's actual quota, before that
  mistake reaches a real cloud API call.
- **`priority_class` (optional, default `"standard"`, validated against
  `["standard", "high", "low"]`).** This is the textbook sane-default
  case from Part 2 of the lesson: the overwhelming majority of pools are
  fine at `"standard"` and should never have to think about this variable
  at all, but the rare caller with a genuinely latency-sensitive
  production workload (`research`, in the example call sites) needs the
  ability to override it explicitly. The `allowed_values` validation
  exists because an unconstrained free-text priority class invites the
  exact drift Part 2 warns about -- one team spells it `"High"`, another
  `"urgent"`, and Kubernetes' actual `PriorityClass` objects don't match
  either.
- **`enable_autoscaling` (optional, default `true`).** Nearly every pool
  should participate in cluster autoscaling; the rare exception (a fixed,
  reserved-capacity commitment that must never shrink or grow on its own)
  is exactly the kind of call site that should have to say so explicitly,
  while every other caller gets the sane behavior for free.

## Why these four things are hardcoded conventions, not variables

- **The tag schema (`team`, `owner`, `managed-by`, `module` keys).** This
  is Part 2's clearest example of "exposing this as a variable would only
  invite the inconsistency modules exist to prevent." If `tag_key_for_team`
  were a variable, one team would call it `"team"`, another `"owner"`,
  another `"squad"` -- and the cost-attribution tooling (Week 11) reading
  tags across the fleet would have to handle all of them. Consistency
  here is the entire point of the module existing; a caller has zero
  legitimate reason to want a different tag *key* (as opposed to a
  different tag *value*, which `team_name` already supplies).
- **The naming pattern (`${team_name}-${gpu_type}-pool`).** Same
  reasoning: every team benefits from a name they can predict and every
  other team can read in the cloud console without translation. Making
  the pattern itself configurable would let each team invent its own
  scheme, recreating the "inconsistent naming makes the console
  unreadable across teams" problem Part 4 names directly.
- **The quota-request workflow (every pool calls the internal
  quota-check submodule automatically; no opt-out).** This one is
  deliberately non-negotiable: Part 4's four-teams-with-no-shared-module
  story describes quota handling done "ad hoc, if at all, per team" as
  one of the concrete costs of skipping a shared module. Making
  quota-checking opt-in via a variable would let a caller silently choose
  the bad behavior the module exists to prevent -- so it isn't a choice
  a caller gets to make at all.
- **The GPU node taint (`nvidia.com/gpu=present:NoSchedule`).** Every
  GPU-backed node pool this module creates should reject non-GPU-tolerant
  workloads from landing on expensive GPU capacity by accident -- there's
  no team-specific reason to want this behavior different, and exposing
  it as an override would reintroduce exactly the kind of accidental,
  expensive misconfiguration a shared module exists to close off.

## The honest cost of this design

This design has a real leaky-abstraction cost, per Part 4: a caller who
only reads their own `module "research_pool" { ... }` block cannot tell,
without reading this interface, that they got a specific tag schema, a
specific naming pattern, an automatic quota check, and a GPU taint applied
-- they have to trust the module's description fields (or read
`main.tf`) to know what actually happened. This design mitigates that the
way Part 4 recommends: every variable carries a real `description`
explaining not just its type but its *intent* and, for optional
variables, what the default actually is and when to override it; the
enum-like variables (`gpu_type`, `priority_class`) are constrained with
`validation` so a typo fails immediately rather than silently; and the
module stays scoped to exactly one thing -- provisioning a GPU node pool
-- rather than growing into a module that also handles storage,
networking, or IAM.
