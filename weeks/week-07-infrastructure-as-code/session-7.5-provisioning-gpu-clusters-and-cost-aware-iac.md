# Session 7.5: Provisioning GPU Clusters & Cost-Aware IaC

**Week:** 7 — Infrastructure as Code
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Sessions 7.2–7.4 taught Terraform's mechanics — resources, state, modules — mostly against infrastructure whose cost per unit is small enough that a mistake is an annoyance, not a crisis: a `t3.micro` sitting idle overnight is a rounding error on the bill. GPU infrastructure breaks that assumption completely. A single `p4d.24xlarge` instance can cost more per hour than an entire month of ordinary CPU infrastructure, GPU capacity itself is often rationed by the cloud provider before you can even provision it, and a handful of forgotten, unattributed GPU node pools left running over a weekend is a real, painful line item — not a rounding error.

This chapter is about the three specific ways Infrastructure as Code has to change once GPUs, not CPUs, are the resource being provisioned: treating the **quota request** itself as something to manage deliberately rather than as an invisible prerequisite; choosing **spot vs. on-demand vs. reserved** capacity per workload instead of by habit; and making **cost-attribution tagging mandatory and machine-enforced**, not just a wiki page nobody reads. Get this right and a platform team can answer "who is spending what, on what, and why" at any moment, and can provision fault-tolerant training work at a fraction of on-demand cost without ever risking that discount landing under a latency-sensitive serving workload by accident. Get it wrong and you get exactly what shows up in a painful monthly cloud bill review: GPU spend nobody can attribute to a team, capacity requests stuck for weeks because nobody codified the ask, and a training job's cheap spot instances reclaimed mid-inference-request because nobody drew the line between "fine to interrupt" and "must never be interrupted."

---

## Part 1: The GPU Quota Request Bottleneck

Every major cloud provider enforces a **quota** (AWS calls it a service quota; GCP calls it a quota; Azure calls it a limit) on how many GPU-backed instances — often broken down by specific instance family and region — an account is allowed to run at once. This is not the same thing as "does the provider physically have GPUs available right now" (that's capacity, a separate and even less controllable constraint) — quota is a **permission ceiling** the provider sets on your account, and by default, for the specific high-demand GPU families most AI infrastructure actually needs, that default ceiling is often zero or close to it.

Raising it is, by default, a **slow, manual process**: you file a quota-increase request (a support ticket, or a dedicated quota-request console) stating the instance family, region, and desired limit, along with a business justification, and a human on the provider's side reviews and approves it — commonly on the order of days, sometimes weeks for the largest, most contested GPU families. This is a hard, structural fact about GPU infrastructure that CPU-era Terraform habits don't prepare you for: you cannot simply `terraform apply` your way to GPU capacity that your account's quota doesn't already allow, no matter how correct your `.tf` files are. `terraform apply` will fail with a capacity or quota-exceeded error from the provider's API, and no amount of retrying the same plan fixes it — the constraint isn't in your configuration, it's in an approval queue somewhere in the cloud provider's back office.

<div class="what-is">
<span class="label">What is... the difference between quota and capacity?</span>
Quota is a ceiling on what your account is *allowed* to request — a permission, checked instantly at request time, and something you can (eventually) get raised. Capacity is whether the provider's data centers *physically have* unclaimed GPUs of the type you want, in the region you want, right now — something no amount of quota can force into existing if the provider is genuinely sold out. Getting quota approved does not guarantee capacity is available the moment you ask for it; it only removes the permission-based reason your request could fail. Both matter, and they fail in genuinely different ways: a quota rejection is deterministic and about *you*; a capacity shortfall is transient and about *everyone else* also wanting the same scarce hardware in the same region at the same time.
</div>

**Why this justifies codifying the request workflow, not just enduring it.** Because the raise is slow and manual, and because a real organization ends up filing many of these requests over time — different teams, different regions, different instance families, as projects grow — the request itself becomes worth managing as code, the same way everything else in this course has: a versioned record of exactly what was requested, for which team, in which region, with what justification, and its current status (`requested`, `approved`, `denied`), reviewed the same way a Terraform module change is reviewed, in a pull request. This isn't automation of the approval itself (that step is still, for now, largely a human on the provider's side) — it's turning "someone remembers we asked for this, probably" into an auditable, greppable artifact that survives someone leaving the team.

<div class="real-world">
<span class="label">Quota requests are starting to become literally Terraform-manageable</span>
<ul>
<li>Some providers now expose service quota increases as an actual Terraform resource — AWS's <code>aws_servicequotas_service_quota</code> resource, for instance, lets you declare a desired quota value for a given service/quota code and region directly in <code>.tf</code> files, with Terraform tracking whether the request has been applied.</li>
<li>This doesn't remove the human review step on the provider's side, or make approval instant — but it does mean the request itself, and its desired target value, live in version control next to everything else your infrastructure needs, instead of in a support ticket only one person remembers filing.</li>
<li>Where a provider doesn't expose this as a resource yet, the same discipline still applies manually: track the request (instance family, region, desired limit, business justification, current status) as a reviewed, versioned file in the same repository as the Terraform that will eventually consume that quota once it's approved.</li>
</ul>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>GPU quota is a provider-set permission ceiling, separate from physical capacity availability — raising it is, by default, a slow, manual, human-reviewed process, often days to weeks.</li>
<li><code>terraform apply</code> cannot talk its way past a quota your account doesn't have; the constraint lives in the provider's approval queue, not in your configuration.</li>
<li>Because the process is slow and repeats across teams and regions, tracking quota requests as versioned, reviewed artifacts (and, where a provider supports it, as an actual Terraform resource) turns an invisible prerequisite into an auditable one.</li>
</ul>
</div>

---

## Part 2: Spot/Preemptible GPU Instances — Cheap, Reclaimable Capacity

A cloud provider's GPU fleet is never fully booked by on-demand and reserved customers at every moment — there's usually unused capacity sitting idle. **Spot instances** (AWS's term; GCP calls the same idea preemptible or Spot VMs) are the provider's way of selling that unused capacity at a steep discount — commonly 60–90% off the on-demand rate — in exchange for one binding condition: the provider can **reclaim it with short notice** (on the order of a couple of minutes, sometimes seconds) whenever it needs that capacity back for a paying on-demand or reserved customer.

That trade — a deep discount in exchange for "we can take it back without much warning" — makes spot capacity an excellent fit for some GPU workloads and a genuinely dangerous fit for others, and the difference is entirely about how badly an interruption hurts.

<div class="what-is">
<span class="label">What is... a good fit for spot GPU capacity?</span>
<strong>Fault-tolerant, checkpointed batch training.</strong> A fine-tuning or pretraining job that periodically writes its model state to durable storage can be interrupted mid-run, get its instance reclaimed, and simply resume from the last checkpoint on a new instance once spot capacity is available again — the job runs a bit slower in wall-clock time (interruptions plus resume overhead), but at 60–90% of the cost, for work that was never time-critical to the minute in the first place. The worse case — losing progress back to the last checkpoint — is an annoyance, not an incident.
</div>

<div class="what-is">
<span class="label">What is... a bad fit for spot GPU capacity?</span>
<strong>Latency-sensitive inference / live model serving.</strong> A pod serving real-time inference traffic has no meaningful concept of "checkpoint and resume" — the moment its instance is reclaimed, in-flight requests fail and the serving capacity behind them simply vanishes until a replacement schedules elsewhere, which is neither instant nor guaranteed. For traffic with a real SLA, an unpredictable multi-minute capacity loss at an unpredictable moment is not a discount worth taking — it is a reliability incident with a cost-savings label on it.
</div>

```
Spot: research-training-pool         Spot: inference-serving-pool (BAD FIT)

  Checkpointed job runs on spot         Live traffic served from spot
  Interrupted -> resume from last       Interrupted -> in-flight requests
  checkpoint on new spot capacity       fail, capacity vanishes mid-SLA
  Cost: ~60-90% off on-demand           "Discount" cost: an incident
```

<div class="real-world">
<span class="label">Spot has its own, separate quota</span>
<ul>
<li>Spot capacity for GPU instance families is usually gated by its own quota, distinct from the on-demand quota for the same instance family — approving one does not automatically approve the other.</li>
<li>This means Part 1's quota-request discipline has to be applied twice for a team that wants both on-demand headroom and spot capacity for the same instance type — a detail that's easy to miss until a spot-based training pipeline's first real deploy fails on a quota error nobody expected, because only the on-demand request was ever filed.</li>
</ul>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Spot/preemptible GPU capacity is unused provider capacity sold at a steep discount (commonly 60–90% off) with a binding trade-off: it can be reclaimed with short notice.</li>
<li>Good fit: fault-tolerant, checkpointed batch training, where an interruption costs a resume-from-checkpoint delay, not lost correctness.</li>
<li>Bad fit: latency-sensitive live inference, where an interruption is a reliability incident, not an acceptable discount trade-off.</li>
<li>Spot quota is typically separate from on-demand quota for the same instance family — both may need to be requested independently.</li>
</ul>
</div>

---

## Part 3: On-Demand vs. Reserved vs. Spot — Parameterize It, Don't Hardcode It

Spot is one point on a three-way spectrum, and a real platform ends up needing all three, for genuinely different workloads, often within the same cluster:

- **On-demand** — full price, no commitment, no interruption risk beyond ordinary capacity/quota limits. The safe default for anything that isn't explicitly fault-tolerant, and the right choice when a workload's tolerance for interruption hasn't been deliberately evaluated yet.
- **Reserved** (or committed-use/Savings Plans, depending on the provider) — a 1- or 3-year commitment (or an upfront payment) in exchange for a meaningfully lower rate, commonly 30–60% off on-demand, applied automatically against matching usage. The right fit for a **steady, predictable baseline** — the always-on inference fleet sized for a floor of traffic that's realistically never going away, where the discount is real money and there's no interruption risk to weigh against it at all.
- **Spot** — the deepest discount, with the reclaim risk covered in Part 2. Right for fault-tolerant, checkpointed, batch-shaped work only.

The Infrastructure-as-Code mistake this chapter is built to head off: hardcoding one of these three into a GPU node-pool module, or worse, writing three near-duplicate modules (one per capacity type) that all drift independently the moment someone fixes a bug in one but not the others. The fix is the same principle Session 7.3 established for modules generally — **parameterize the thing that varies, don't fork the code that doesn't** — applied specifically to capacity type:

```hcl
# variables.tf
variable "capacity_type" {
  description = "How this node pool's GPU capacity is purchased."
  type        = string

  validation {
    condition     = contains(["on_demand", "spot", "reserved"], var.capacity_type)
    error_message = "capacity_type must be one of: on_demand, spot, reserved."
  }
}
```

One module, one `capacity_type` variable, and every calling module (research training, inference serving, a shared experimentation pool) decides its own value based on its own actual tolerance for interruption — not based on whichever value happened to get copy-pasted into the original module first.

<div class="what-is">
<span class="label">What is... the subtlety with "reserved" specifically?</span>
Unlike <code>on_demand</code> and <code>spot</code>, choosing <code>reserved</code> usually does <em>not</em> change anything about how the instance is actually launched — the launch configuration looks identical to an on-demand instance. What changes is a separate, already-purchased commitment (the Reservation or Savings Plan) that the billing system automatically matches against qualifying on-demand usage after the fact, applying the discounted rate retroactively on the bill. Treating <code>capacity_type = "reserved"</code> as a value in your Terraform variable is still useful — it documents intent and lets a cost-estimation tool (this session's exercise) apply the right rate — but it's worth being precise that it's a **billing-time match**, not a **launch-time mechanism**, unlike the very real technical difference between an on-demand and a spot launch.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>On-demand, reserved, and spot are three genuinely different cost/risk trade-offs — full price/no risk, discounted/committed-and-predictable, deepest-discount/reclaimable.</li>
<li>A real cluster needs all three simultaneously, for different workloads — parameterize <code>capacity_type</code> as a validated Terraform variable per node pool, rather than hardcoding one value or forking the module per capacity type.</li>
<li>"Reserved" is a billing-time match against a separate pre-purchased commitment, not a change to how the instance itself launches — unlike the real technical difference between on-demand and spot.</li>
</ul>
</div>

---

## Part 4: Mandatory Cost-Attribution Tagging via Terraform Variable Validation

None of Parts 1–3 matter if, once GPU infrastructure is actually running, nobody can answer the one question that determines whether any of this was worth it: **which team, which project, which environment is this specific spend for?** On ordinary CPU infrastructure, an untagged resource is a minor bookkeeping gap. On GPU infrastructure, where a handful of forgotten or misattributed node pools can be the difference between a normal month and a five-figure surprise on the cloud bill, untagged spend is not a bookkeeping gap — it's the mechanism by which runaway cost goes unnoticed until someone finally reads the monthly invoice line by line.

The fix is not a wiki page telling engineers to "please remember to tag your resources" — policy that depends on memory and goodwill is exactly the kind of control that quietly stops working the moment the team is busy, new, or under deadline pressure. The fix is making the tags **mandatory and machine-enforced**, at the exact point where a resource is about to be created, using the same Terraform `validation` block mechanism from Part 3:

```hcl
# variables.tf
variable "tags" {
  description = "Mandatory cost-attribution tags for every GPU resource."
  type        = map(string)

  validation {
    condition = alltrue([
      for key in ["team", "project", "environment"] :
      contains(keys(var.tags), key) && length(var.tags[key]) > 0
    ])
    error_message = "tags must include non-empty values for: team, project, environment."
  }
}
```

A `terraform plan` (or `apply`) that supplies a `tags` map missing any of `team`, `project`, or `environment` — or supplying one as an empty string — fails immediately, before anything is provisioned, with a clear error naming exactly which requirement wasn't met. There is no path to a running, untagged GPU resource through this module at all.

<div class="what-is">
<span class="label">What is... why tagging is "the single biggest lever" against runaway GPU spend?</span>
Every cost-allocation report a cloud provider (or a third-party FinOps tool) can generate is only as good as its join key — and tags are that join key. A GPU bill with consistent <code>team</code>/<code>project</code>/<code>environment</code> tags on every resource can be sliced instantly into "who spent what, on what, in which environment," the moment the bill lands, with zero manual reconciliation. A GPU bill with inconsistent or missing tags can't be sliced that way at all — someone has to reconstruct spend attribution by hand, after the fact, usually from memory or from Slack history, which is slow, error-prone, and often simply never done, meaning the spend stays invisible indefinitely. Enforcing the tags at the Terraform layer, rather than hoping they get added later, is what makes every future cost report trustworthy on day one instead of retroactively.
</div>

<div class="real-world">
<span class="label">Reasoning about the friction, honestly</span>
<ul>
<li>Rejecting an untagged <code>apply</code> is real, immediate friction: an engineer's plan fails, their work is blocked, and they have to go add three specific tag values before they can proceed — annoying in the moment, every time it happens.</li>
<li>The alternative isn't "no friction" — it's the <em>same</em> friction, deferred and multiplied: a finance or platform team discovering weeks later that a chunk of the GPU bill can't be attributed to anyone, having to interview teams after the fact to reconstruct who was responsible, with no guarantee the answer is ever fully recovered.</li>
<li>A validation failure at <code>plan</code> time costs one engineer a few minutes, right now, with a specific, actionable error message. An unattributed line item on next month's invoice costs a platform or finance team hours of forensic work, potentially unrecoverably, weeks after the spend already happened. The friction is real; it is also, by a wide margin, the cheaper failure mode.</li>
</ul>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Untagged GPU spend is not a minor bookkeeping gap — on infrastructure this expensive, it's how runaway cost goes unnoticed until the monthly bill arrives.</li>
<li>A Terraform variable <code>validation</code> block enforcing non-empty <code>team</code>/<code>project</code>/<code>environment</code> tags rejects an untagged resource at <code>plan</code> time, before anything is ever provisioned — no reliance on memory or policy documents.</li>
<li>The friction of a rejected, untagged <code>apply</code> is real, but it's cheap and immediate compared to the alternative: the same gap discovered, and much harder to fix, weeks later on an actual invoice.</li>
</ul>
</div>

---

## Part 5: Worked Example — A GPU Node Pool Module, Spot vs. On-Demand, and Required Tags

Put Parts 1–4 together into one module two different teams actually call, plus a broken third call that shows the tagging validation doing its job.

```hcl
# modules/gpu-node-pool/variables.tf
variable "instance_type" { type = string }
variable "node_count"    { type = number }

variable "capacity_type" {
  type = string
  validation {
    condition     = contains(["on_demand", "spot", "reserved"], var.capacity_type)
    error_message = "capacity_type must be one of: on_demand, spot, reserved."
  }
}

variable "tags" {
  type = map(string)
  validation {
    condition = alltrue([
      for key in ["team", "project", "environment"] :
      contains(keys(var.tags), key) && length(var.tags[key]) > 0
    ])
    error_message = "tags must include non-empty values for: team, project, environment."
  }
}
```

```hcl
# modules/gpu-node-pool/main.tf
resource "aws_launch_template" "gpu_node" {
  name_prefix   = "${var.tags["project"]}-gpu-"
  instance_type = var.instance_type

  dynamic "instance_market_options" {
    for_each = var.capacity_type == "spot" ? [1] : []
    content {
      market_type = "spot"
    }
  }

  tag_specifications {
    resource_type = "instance"
    tags          = merge(var.tags, { CapacityType = var.capacity_type })
  }
}

resource "aws_autoscaling_group" "gpu_pool" {
  desired_capacity    = var.node_count
  min_size            = var.node_count
  max_size            = var.node_count

  launch_template {
    id      = aws_launch_template.gpu_node.id
    version = "$Latest"
  }
}
```

```hcl
# environments/research/main.tf -- checkpointed training: spot is a good fit, fully tagged
module "research_gpu_pool" {
  source        = "../../modules/gpu-node-pool"
  instance_type = "p4d.24xlarge"
  node_count    = 4
  capacity_type = "spot"
  tags = {
    team        = "research-ml"
    project     = "llm-pretrain"
    environment = "dev"
  }
}

# environments/inference/main.tf -- live serving: on-demand, fully tagged
module "inference_gpu_pool" {
  source        = "../../modules/gpu-node-pool"
  instance_type = "g5.2xlarge"
  node_count    = 6
  capacity_type = "on_demand"
  tags = {
    team        = "platform-ml"
    project     = "llm-inference"
    environment = "prod"
  }
}

# environments/experiment/main.tf -- missing "environment" -- will NOT plan
module "broken_gpu_pool" {
  source        = "../../modules/gpu-node-pool"
  instance_type = "g5.2xlarge"
  node_count    = 2
  capacity_type = "spot"
  tags = {
    team    = "research-ml"
    project = "llm-pretrain"
  }
}
```

Running `terraform plan` against the third caller fails immediately, before any AWS API is ever touched:

```
╷
│ Error: Invalid value for variable
│
│   on environments/experiment/main.tf line 1, in module "broken_gpu_pool":
│    1: module "broken_gpu_pool" {
│
│ tags must include non-empty values for: team, project, environment.
│
│ This was checked by the validation rule at
│ modules/gpu-node-pool/variables.tf:15,3-13.
╵
```

`research_gpu_pool` correctly puts checkpointed, interruption-tolerant training on the cheapest capacity type; `inference_gpu_pool` correctly keeps live serving traffic off reclaimable capacity entirely; and `broken_gpu_pool` never gets the chance to run at all — the missing `environment` tag is caught at `plan` time, with a specific, actionable error, exactly the friction Part 4 argued is worth accepting.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>One module, parameterized by <code>capacity_type</code> and a validated <code>tags</code> map, serves both a spot-appropriate training workload and an on-demand-only serving workload without any code forking.</li>
<li>A caller missing a required tag never reaches AWS at all — <code>terraform plan</code> fails immediately with a specific, named error, before any resource is created.</li>
<li>This is the concrete, worked version of Part 4's argument: the friction of a failed <code>plan</code> is small, immediate, and named — a strictly better failure mode than discovering the same gap on next month's bill.</li>
</ul>
</div>

---

## Points to Remember

- **GPU quota is a provider-set permission ceiling, separate from physical capacity** — raising it is a slow, manual, human-reviewed process by default, and `terraform apply` cannot route around a quota your account doesn't have. Tracking quota requests as versioned, reviewed artifacts (and, where supported, as an actual Terraform resource) turns an easy-to-forget prerequisite into an auditable one.
- **Spot/preemptible GPU capacity trades a steep discount (commonly 60–90% off) for the provider's right to reclaim it with short notice** — an excellent fit for fault-tolerant, checkpointed batch training, and a dangerous fit for latency-sensitive live inference, where an interruption is a reliability incident, not an acceptable trade-off. Spot quota is typically separate from on-demand quota for the same instance family.
- **On-demand, reserved, and spot are three genuinely different cost/risk trade-offs a real cluster needs simultaneously** — parameterize `capacity_type` as a validated Terraform variable per node pool rather than hardcoding one value or forking the module. "Reserved" is a billing-time match against a pre-purchased commitment, not a change to how the instance launches.
- **Mandatory `team`/`project`/`environment` tagging, enforced via a Terraform variable `validation` block, is the single biggest lever against runaway, unattributed GPU spend** — it rejects an untagged resource at `plan` time, before anything is provisioned, rather than relying on a policy document nobody reads under deadline pressure.
- **The friction of a rejected, untagged `apply` is real but cheap** — a few minutes, right now, with a specific error. The alternative is the same gap, discovered weeks later on an actual invoice, and far more expensive to trace and fix after the fact.
- **The Core/Pro framing applies here too:** knowing why GPU quota is slow, why spot fits some workloads and not others, and reading a tagging-validation error correctly is Core-path fluency every engineer provisioning GPU infrastructure needs. Designing a full cost-attribution tagging policy and spot/on-demand decision framework for a mixed research/inference fleet, with a written savings estimate, is the Pro-path, architect-owned extension this session's project takes on directly.

---

## Quick Check: Fill in the Blanks

1. Raising a GPU __________ is, by default, a slow, manual process reviewed by a human on the cloud provider's side — it is not the same thing as physical capacity availability.
2. __________ GPU instances offer a steep discount (commonly 60–90% off) in exchange for the provider's right to reclaim them with short notice.
3. A fine-tuning job that periodically writes checkpoints to durable storage is a good fit for spot capacity; a __________ workload with a real SLA is a bad fit, because an interruption is a reliability incident, not an acceptable trade-off.
4. Rather than hardcoding one capacity type or forking a module per capacity type, a GPU node-pool module should expose __________ as a validated Terraform variable, letting each calling workload decide.
5. A Terraform variable __________ block enforcing non-empty `team`/`project`/`environment` tags rejects an untagged resource at `plan` time, before anything is ever provisioned.

**Answers:** 1. quota — 2. Spot (preemptible) — 3. latency-sensitive inference — 4. capacity_type — 5. validation

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.5-quiz.md`](../../assessments/quizzes/week-07/session-7.5-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.5-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.5-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**GPU Cost-Aware Provisioning Estimator.** You'll implement a cost estimator for a batch of proposed GPU node-pool configs — computing monthly cost from instance type, count, and capacity type against a small price table, and rejecting any pool that's missing a required cost-attribution tag, exactly as a Terraform variable validation rule would. Full instructions: [`codebase/exercises/week-07/session-7.5/`](../../codebase/exercises/week-07/session-7.5/).

## Pro path — extended challenge

Design a full cost-attribution tagging policy and a spot/on-demand/reserved decision framework for a mixed research/inference GPU fleet, and write a concrete, evidence-based cost-savings estimate for applying it.

## What's next

Session 7.6 — **Week 7 Lab: Mini Build Day** — pulls together everything from this week (why IaC, Terraform fundamentals, modules, state management, and this session's GPU provisioning and cost-attribution controls) into one hands-on build.
