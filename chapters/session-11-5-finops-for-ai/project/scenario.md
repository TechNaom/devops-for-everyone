# Scenario: A Showback-to-Chargeback Rollout for `ml-shared-gpu`

`ml-shared-gpu` is the same 8-node shared GPU cluster from this session's
lesson: six teams — `search-team`, `support-eng`, `agents-platform`,
`recommendations`, `fraud-detection`, and `growth-experiments` — submit
inference and fine-tuning jobs to one shared scheduler, and the cluster's
monthly bill has always landed as a single line item with no breakdown.
Two months ago, a Saturday spend spike of $18,000 above baseline was never
traced to a cause, because nothing in the cluster's setup could tell one
team's usage apart from another's. It was absorbed as an unexplained
anomaly. Finance has now asked platform engineering for a real plan: get
this cluster to the point where a spike like that is attributable within
minutes, not unexplainable indefinitely — and, eventually, get individual
teams' budgets to actually reflect their own usage instead of everyone
implicitly splitting one shared number six ways regardless of who caused
what.

## What exists today

- **Scheduling:** one shared Kubernetes-based scheduler across all 8 GPU
  nodes. Jobs are submitted with a `team` label today (added recently,
  after the $18,000 incident, as a first partial fix) but **no `feature`
  or `job-purpose` label**, and the `team` label is optional — roughly 30%
  of jobs in the last month were submitted with no `team` label at all,
  meaning they're currently unattributable regardless of what dashboard
  gets built on top of the data.
- **Billing granularity:** the cloud provider bills the cluster as one
  reserved-capacity line item per month, not per-node or per-job — so
  "how much did this one job cost" isn't a number the provider hands over
  directly; it has to be derived from the job's actual GPU-time usage
  against the cluster's known blended hourly rate.
- **Current visibility:** a single Grafana panel shows total cluster GPU
  utilization over time. There is no per-team or per-feature cost view at
  all — the $18,000 spike was visible as "utilization was unusually high
  that Saturday," with nothing further.
- **Organizational context:** three of the six teams (`search-team`,
  `support-eng`, `recommendations`) are relatively stable, predictable
  users of the cluster. `agents-platform` and `growth-experiments` run
  bursty, experimental workloads — new agents and new experiment variants
  get tried constantly, and both teams have said openly that occasional
  cost spikes are an expected side effect of that kind of work, not
  automatically a problem. `fraud-detection` runs one large, steady nightly
  batch job and nothing else.

## The task

Design a **showback-to-chargeback rollout plan**: what attribution has to
be true before any dashboard or billing model can work at all, a showback
phase teams can actually use, and the specific, disclosed criteria that
would justify moving from showback to chargeback for this cluster — not as
an abstract policy question, but grounded in this specific cluster's real
gaps (the missing labels, the unattributable 30%, two teams whose bursty
workloads make a naive threshold-based anomaly check noisier than it would
be for a steady team). This project is the direct run-up to Session 11.6's
build: a full cost-attribution dashboard for this exact cluster.

## Core path vs. Pro path in this session

The Core-path takeaway: given clean, complete usage data, a script can
break an aggregate bill into per-team/per-feature line items and flag a
statistical outlier. The Pro-path judgment: real usage data is rarely
clean or complete on day one — 30% of this cluster's jobs currently carry
no team label at all — and designing the rollout that gets from "we can't
attribute a third of our spend" to "teams trust a chargeback number enough
to be billed against it" is a genuinely different, harder problem than
writing the report itself. Deciding what has to be fixed first, what
"good enough" attribution accuracy looks like before chargeback is
justified, and how disputes get resolved without breaking trust in the
whole system, is the real work this project asks you to reason through.
