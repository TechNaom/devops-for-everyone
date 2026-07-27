# Session 7.3 Quiz Answers: Modules & Reusable Infrastructure

---

**1. Answer: B.**
A Terraform module is a reusable, parameterized bundle of resources with a
declared interface — input variables in, output values out — exactly like a
function. A root module (or another module) calls it via a `module` block
with a specific set of input values, the same way calling code invokes a
function rather than re-implementing its body. Answer A describes
copy-paste, which is precisely the anti-pattern the lesson contrasts
modules against — a module is referenced, not copied, so a fix to the
module source is available to every caller. Answer C is false: a module
can be called any number of times from any number of `module` blocks, each
with different inputs (this is exactly how one `gpu-node-pool` module
serves four different teams). Answer D is false: a module is *built out
of* `variable`, `resource`, and `output` blocks — it doesn't replace them,
it wraps them with a callable interface.

---

**2. Model answer.**
A copy of a `.tf` file is a fork, not a live reference back to a shared
source — the moment `staging/main.tf` and `prod/main.tf` exist as two
separate files with the same starting content, nothing mechanically keeps
them synchronized going forward. When someone fixes a bug in one copy
(commonly whichever environment had the incident that surfaced it), that
fix lives only in the file it was applied to; every other copy silently
keeps the old, buggy configuration until someone notices the divergence
and manually re-applies the same fix everywhere else. "Be more
disciplined" doesn't fix this because the problem isn't a lapse in
attention — it's structural: there is no mechanism forcing every copy to
stay in sync, so consistency depends entirely on every engineer,
every time, remembering to propagate every change to every other copy by
hand, which reliably fails to happen as the number of environments and
teams grows. A module fixes this by construction: every call site
references the same underlying module source, so a fix applied once is
available to every caller automatically the next time they re-plan.

---

**3. Model answer.**
Making `region` a required variable with no default forces every single
caller — including the 95% of callers who would always pass the exact
same value anyway — to explicitly set it, which adds interface surface
area with no real benefit for the overwhelming majority of use cases.
This is exactly the "too many things a caller has to think about" problem
the lesson warns against: every required variable is something every
caller has to understand and set correctly, whether or not it usually
varies. The fix is giving `region` a sane default equal to the
organization's standard region (e.g. `default = "us-east-1"`) while still
declaring it as an overridable variable — the 95% of call sites that never
set it get the correct value for free and never have to think about it,
while the 5% of callers who genuinely need a different region can still
pass `region = "eu-west-1"` explicitly. A sane default doesn't remove
flexibility; it removes the *tax* of exercising flexibility nobody needs
most of the time.

---

**4. Model answer.**
With no `ref` (or `version`) qualifier at all, the module source resolves
to whatever the latest commit on the module repository's default branch
happens to be at the moment `terraform init` runs — there is no pin, so
there is no guarantee two different `init` runs, even minutes apart, pull
the identical module code. What can silently go wrong: the module's own
maintainer pushes a change to that default branch — adding a new required
variable, changing a hardcoded convention, altering a resource's
behavior — completely unrelated to anything this particular team is doing,
and the very next time this team runs `terraform init` (in a CI pipeline
re-running nightly, for instance), they silently pick up that change with
zero warning, zero review opportunity, and (from their own side) zero
code changes of their own to explain why their plan suddenly looks
different or fails outright. Pinning with `?ref=v1.4.0` (a tag) or a
specific commit SHA means this team only adopts a new module version when
they deliberately bump that pin themselves.

---

**5. Model answer.**
Left to write their own GPU-node-pool provisioning code independently,
four teams commonly diverge on: (1) tagging — different tag key names, or
some teams tagging inconsistently or not at all, which directly breaks any
cost-attribution tooling trying to read tags consistently across the
fleet; (2) naming conventions — inconsistent node-pool names that make the
cloud console unreadable across teams and complicate any tooling trying
to enumerate pools programmatically; (3) priority-class handling — some
teams remembering to set an appropriate priority class for their
workloads and others leaving it at whatever the platform default happens
to be, producing inconsistent scheduling behavior under contention; and
(4) quota-request handling — some teams requesting GPU quota properly
ahead of provisioning and others hitting quota failures at apply time
because nobody built that step into their ad hoc code. A shared
`gpu-node-pool` module fixes all four by construction rather than by
policy memo: every caller gets the same hardcoded tag schema and naming
pattern (Part 2/4's "convention," not a variable, precisely because
consistency here is the point), the same sane default for priority class
(with the option to override it, as `team_name`/`gpu_type`/`gpu_count`
genuinely need to vary per caller), and the same quota-aware provisioning
logic every single time the module is called, regardless of which team is
calling it.

---

**6. Model answer.**
This is the leaky-abstraction cost the lesson names directly: the module
hides its internal defaulting logic on purpose (that's what makes it
reusable and consistent), but that same hiding means a caller who only
reads their own `module` block — where they never set `priority_class` at
all — has no way to know a default was applied, or what that default's
value even is, without going and reading the module's own
`variables.tf`. Two concrete changes that reduce this confusion going
forward: first, give every variable with a non-obvious default a real
`description` field stating the default's value and intent (e.g. "Priority
class for scheduling; defaults to `standard` if not set — use `high` only
for latency-sensitive production workloads"), so a caller can understand
what they're getting without leaving the variable declaration; second,
expose the actually-applied values as module outputs (e.g. an
`effective_priority_class` output reflecting whatever value — default or
override — was actually used) so a caller can verify what was provisioned
by reading the module's own outputs instead of having to infer it or dig
into `main.tf`. Neither change removes the abstraction (nor should it) —
they make the abstraction's behavior legible from the outside without
requiring a caller to read the module's internals to understand what
happened.
