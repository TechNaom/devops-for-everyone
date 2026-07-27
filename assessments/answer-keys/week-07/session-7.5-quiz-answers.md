# Session 7.5 Quiz — Answer Key & Grading Guidance

---

**1. Answer: A**

GPU quota is a provider-set permission ceiling on a specific account, separate from whether the provider has physical GPU capacity available — and by default, it's often set at or near zero for high-demand GPU instance families. Raising it is a slow, manual, human-reviewed process (commonly days to weeks), and no amount of retrying a syntactically correct `terraform apply` fixes a quota the account doesn't already have approved — the constraint lives in the provider's approval queue, not in the Terraform configuration. B, C, and D describe genuinely different failure modes (a syntax error, a corrupted state file, a missing credential) that would surface with distinctly different error messages, not a quota/capacity error specifically.

Grading guidance: full credit requires selecting A and, ideally, naming that retrying the same `apply` will not fix a quota problem.

---

**2. Model answer.**

Checkpointed batch training periodically writes its model state to durable storage, so when a spot instance is reclaimed, the job can simply resume from its last checkpoint on new capacity once it's available again — the cost is a delay (interruption plus resume overhead), not lost correctness or a failed deliverable, which is an acceptable trade-off for a 60–90% discount on work that was never time-critical to the minute. Live inference has no equivalent "checkpoint and resume" — the instant its instance is reclaimed, in-flight requests fail outright and serving capacity vanishes until a replacement schedules elsewhere, which is neither instant nor guaranteed. For traffic with a real SLA, that unpredictable capacity loss is a reliability incident, not a discount worth taking.

Grading guidance: full credit requires (a) correctly describing checkpoint-and-resume as the specific mechanism that makes training tolerant, and (b) correctly describing the concrete failure (in-flight request failure, vanished capacity) for inference, not just "inference is more sensitive" without the mechanism.

---

**3. Model answer.**

Hardcoding `capacity_type = "on_demand"` directly into the resource forces every workload that calls this module onto full-price capacity regardless of its actual tolerance for interruption — a checkpointed research training job that could safely run at 60–90% off is stuck paying full price, and "we'll change it later" means either a risky in-place edit under time pressure or, worse, someone forking the module into a near-duplicate "spot version" that immediately starts drifting from the original the next time either one is fixed. The module should instead expose `capacity_type` as a Terraform variable (ideally with a `validation` block restricting it to a known set like `on_demand`/`spot`/`reserved`), so each calling workload — research training, inference serving, an experimentation pool — declares its own value based on its own actual interruption tolerance, with one shared module definition instead of copy-pasted forks.

Grading guidance: full credit requires identifying both problems (workloads stuck on the wrong capacity type, and the module-forking risk of "change it later") and naming the fix as a validated variable, not a hardcoded value.

---

**4. Answer:**

The `apply` (or even an earlier `plan`) **fails immediately, before any resource is created or any provider API is even called**, with a validation error naming exactly which required tag is missing or empty — in this case, `environment`. Terraform's variable `validation` blocks are evaluated during Terraform's own configuration processing, prior to generating a plan against the provider, so the failure is fast, local, and specific — there is no path through this module to a running, untagged GPU resource.

Grading guidance: full credit requires stating that the failure happens before any resource is provisioned (not partway through, and not as a cloud-provider-side rejection) and that the error names the specific missing tag.

---

**5. Model answer.**

Without enforcement, "encouraged in the README" depends entirely on every engineer remembering and choosing to comply, every single time, including under deadline pressure — which is exactly the condition under which optional policy quietly stops being followed. The gap this creates isn't smaller friction, it's the *same* friction, deferred and multiplied: instead of one engineer spending a few minutes adding three tag values right now, with a specific and actionable error message, a platform or finance team discovers weeks later — usually while reviewing an actual invoice — that a chunk of GPU spend can't be attributed to any team or project at all, and has to reconstruct responsibility after the fact, often from memory or chat history, with no guarantee the answer is ever fully recovered. Enforced tagging costs a few minutes, immediately, with a clear fix. Unenforced tagging costs hours of forensic work, later, with an uncertain outcome — the enforced version is cheaper on any honest accounting, not more expensive.

Grading guidance: full credit requires explicitly contrasting the two failure modes (immediate/specific/cheap vs. delayed/uncertain/expensive) rather than simply asserting "enforcement is better" without the mechanism.

---

**6. Model answer.**

Nothing changes about how the instance actually launches — a `capacity_type = "reserved"` instance launches exactly like an on-demand instance; there's no separate "reserved launch mode" the way there genuinely is for spot (which does require different launch configuration, like requesting spot market options). What actually applies the discount is a completely separate mechanism: the pre-purchased Reservation (or Savings Plan) commitment, which the cloud provider's **billing system** automatically matches against qualifying on-demand usage after the fact, applying the discounted rate retroactively on the invoice. Writing `capacity_type = "reserved"` into a Terraform variable is still useful for documenting intent and for cost-estimation tooling, but it's important to be precise that it's a billing-time match against separately-purchased capacity, not a launch-time behavior change like the real, functional difference between an on-demand and a spot instance.

Grading guidance: full credit requires correctly stating that the launch configuration is identical to on-demand, and that the billing system (not the launch mechanism) is what applies the reserved discount, matching it against a separately-purchased commitment.
