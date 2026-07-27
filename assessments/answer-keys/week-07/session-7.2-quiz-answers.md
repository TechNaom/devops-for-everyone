# Session 7.2 Quiz — Answer Key

---

**1. Answer: B.**
A provider is a plugin that translates Terraform's generic engine into calls
against one specific API — the AWS provider knows how to call AWS's API, the
Kubernetes provider knows how to call the Kubernetes API server, and so on.
(A) describes remote state configuration, a separate concern (covered in
Session 7.4). (C) describes the state file, not a provider. (D) is
fabricated — Terraform never automatically reclassifies a resource as a
data source; that distinction is something you declare deliberately.

*Grading guidance:* Full credit for B only. If a learner picks C, it's worth
flagging the state-file/provider confusion directly — they're two different
concepts this chapter deliberately separates.

**2. Answer.**
`plan` compares your configuration's desired state, the state file (what
Terraform believes currently exists), and — for many providers — a live
check against the real API, and prints exactly what it would do to
reconcile them (`+` create, `-` destroy, `~` update in place, `-/+`
destroy-and-recreate) **without executing any of it**. It's the biggest
safety feature because it turns "what will this change actually do" from a
guess based on reading the configuration into an honest, mechanically
generated answer you can read and object to before anything real, costly,
or irreversible happens.

*Grading guidance:* Look for all three comparison points (config, state,
live API/reality) and the explicit "without doing any of it" framing. A
partial answer that only says "it shows you what will happen" without
naming what it's comparing against should get partial credit.

**3. Answer.**
Hand-editing the state file directly can desynchronize what Terraform
believes exists from what's actually real, in a way that doesn't necessarily
show up as an obvious error. If the teammate's manual edit doesn't exactly
match the real resource's actual attributes, the next `plan` can look clean
(because it's diffing against a state file that now lies convincingly) right
up until an `apply` tries to create a duplicate of something already
running, or treats a still-important resource as unmanaged and lets it be
destroyed. The correct approach is to use Terraform's own state
subcommands (`terraform state mv`, `terraform state rm`) or
`terraform import` — tools built specifically so nobody has to hand-edit the
JSON file directly.

*Grading guidance:* Full credit requires naming the specific risk (a
"clean" plan built on inaccurate state, not merely "it might break
something") and naming at least one correct alternative (`terraform state`
subcommands or `terraform import`).

**4. Answer: B.**
A `data` source is for exactly this case — something the configuration
needs to reference but should never own the lifecycle of. Declaring it as a
`resource` (A) would make Terraform believe it's responsible for creating
and destroying a cloud-provider-published AMI, which is both wrong and
likely to fail loudly (or worse, quietly) on `apply` or `destroy`. (C) and
(D) describe unrelated mechanisms — a variable is an input, an output is a
value exposed after apply; neither is how you reference an existing
external object.

*Grading guidance:* Full credit for B only. Partial credit if a learner
picks C but correctly reasons that region-specific AMI lookup is often
implemented *via* a data source with variables/filters feeding it — that
shows real understanding even if the direct answer choice is off.

**5. Answer.**
Region, instance type, and similar values that are likely to differ between
dev/staging/prod (or even between repeated runs in the same environment)
belong in variables with sensible defaults — a variable lets each
environment override the value without touching the configuration itself.
Values that are truly identical everywhere and unlikely to ever need to
differ (a fixed internal tag key, for instance) are reasonable to leave as
literals, though erring toward variables is usually safer as a
configuration gets reused more widely. An AMI ID specifically is a good
candidate for a variable with **no default**, because it's genuinely
region- and environment-specific (an AMI ID from one region is often
invalid in another) and because forcing an explicit value catches a
mistake — deploying with a stale or wrong AMI — at the moment someone runs
`plan`, rather than silently deploying a wrong-but-technically-valid
default that happens to exist in every region by coincidence.

*Grading guidance:* Look for the reasoning about *why* no default is safer
for an AMI specifically (forcing an explicit choice, catching mistakes
early) rather than just "AMI IDs are different per region" without
connecting it to the deliberate absence of a default.

**6. Answer.**
`-/+` means Terraform will destroy the existing resource and create a new
one in its place, rather than updating it in place — a full replacement,
not a modification. Some attributes of a resource (an EC2 instance's AMI is
one of them) can't be changed on a running instance through the underlying
cloud API at all; the only way to "change" the AMI is to terminate the old
instance and launch a new one from the new AMI, which is exactly what
`forces replacement` in the plan output is telling you. It matters that
this shows up in `plan` before `apply` runs because "replace" is a much
bigger, more disruptive action than "update" — it means the instance's ID
changes, any local disk not backed by separate persistent storage is gone,
and anything depending on the old instance's specific ID or IP needs to
adjust. A change someone expected to be a quiet in-place update turning out
to be a full destroy-and-recreate is precisely the kind of surprise `plan`
exists to surface before it happens to a real, possibly expensive, possibly
in-use GPU instance.

*Grading guidance:* Full credit requires (a) correctly explaining `-/+` as
destroy-then-create rather than in-place update, (b) connecting it to the
specific mechanical reason (some attributes force replacement because the
underlying API has no in-place update path for them), and (c) explicitly
tying it back to why surfacing this in `plan` rather than discovering it
during/after `apply` matters.
