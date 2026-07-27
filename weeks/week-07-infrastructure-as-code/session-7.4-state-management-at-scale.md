# Session 7.4: State Management at Scale

**Week:** 7 — Infrastructure as Code
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 7.2 introduced state as the thing Terraform uses to map the resources declared in your `.tf` files to the real infrastructure it already created — the record of "what I built last time," so `terraform plan` can diff desired state against reality instead of guessing. Session 7.3 built on that to design modules a whole team can share. Neither session asked the question this one exists to answer: what happens to that state file the moment more than one engineer, or more than one environment, is involved?

The honest answer is: nothing good, by default. A `terraform.tfstate` file sitting on one engineer's laptop is a single point of failure and a single point of collision — the instant a second engineer runs `apply` against the same infrastructure, both of them are working from a stale or diverging picture of reality, and Terraform has no way to know that. This chapter is about the three things that fix that — remote state, locking, and a deliberate multi-environment strategy — and about a failure mode specific to AI infrastructure: one enormous shared state file that puts a research team's VPC change and an inference team's networking in the blast radius of the same `apply`.

---

## Part 1: Why Local State Doesn't Work for a Team

Terraform's state file is not a nice-to-have log — it's the *only* place Terraform stores the mapping between "the `aws_instance.web` block in my `.tf` file" and "the actual EC2 instance with ID `i-0abc123` running in AWS." Delete the state file and Terraform has no memory of ever having created anything; it will either refuse to proceed or, worse, try to create duplicates of resources that already exist.

**The concrete failure: two engineers, one `apply`, at the same time.** Picture Engineer A and Engineer B, both with a local copy of the same Terraform project, each with their own local `terraform.tfstate` on their own laptop (or worse, a state file checked into the same Git repo, which is its own special disaster — a plaintext, frequently-secret-laden file with unpredictable merge conflicts on every commit). Engineer A runs `terraform apply` to add a new subnet. It succeeds, and *their* local state file now reflects a world with the new subnet in it. Engineer B, working from a state file that was current five minutes ago, runs `terraform apply` to change something unrelated — say, a security group rule. Terraform, working from B's stale state, believes the subnet Engineer A just created doesn't exist. Depending on exactly what's declared, this can go one of a few bad ways: Terraform tries to recreate a resource that's already there and the cloud provider rejects it as a duplicate; or Terraform's plan silently diverges from reality and a later `apply` "fixes" a difference that was never actually wrong, tearing down and rebuilding something that didn't need it. Either way, the two engineers are no longer working from the same picture of reality, and nothing in the tool stopped them from getting there — local state has no concept of "someone else is also working on this."

**This isn't a hypothetical edge case — it's the default outcome of local state plus more than one contributor.** The moment a second person needs to run Terraform against the same infrastructure, local state has already failed, whether or not a collision has visibly happened yet.

---

## Part 2: Remote State Backends

The fix for "everyone has their own local copy of the truth" is the obvious one: store the state file in exactly one shared, versioned location that everyone's Terraform points at, instead of on individual laptops. This is what a **remote state backend** is — a `backend` block in your Terraform configuration that tells Terraform "don't write state to a local file next to my `.tf` files; read from and write to this shared location instead."

The two common shapes of this:

- **A shared object store with versioning** — an S3 bucket (commonly paired with DynamoDB for locking, Part 3) is the canonical example: the state file lives at a known S3 key, every engineer's Terraform reads and writes the same object, and S3 versioning means every previous state is recoverable if a bad `apply` corrupts the current one.
- **A managed Terraform-aware backend** — Terraform Cloud (or Terraform Enterprise) goes a step further: it doesn't just store the state file, it also runs `plan`/`apply` itself in a consistent, shared execution environment, so no one is even running Terraform from a laptop with a possibly-different provider version or a stale local cache.

```
Local state (broken for teams):        Remote state (the fix):

  Engineer A ---> tfstate (laptop A)      Engineer A --\
  Engineer B ---> tfstate (laptop B)                    >--> S3 bucket / Terraform Cloud
  (two divergent "truths", no lock)     Engineer B --/        (one shared, versioned state)
```

Either way, the core property that matters is the same: **one shared, durable, versioned copy of the truth**, not N local copies that can silently diverge. Remote state alone solves the "diverging truth" half of Part 1's problem — but it does *not*, by itself, stop two people from running `apply` against that shared state at the same instant. That's a second, separate mechanism: locking.

---

## Part 3: State Locking

Remote state means everyone reads and writes the same file. It says nothing about what happens if two `apply` operations start *at the same time* against that same file. **State locking** is the mechanism that prevents that: before Terraform starts an operation that will write to state, it acquires a lock; any other Terraform operation that tries to start against the same state key while the lock is held has to wait (or fail outright) instead of proceeding.

**What happens without a lock, concretely.** Two engineers each run `terraform apply` within the same few seconds, both starting from the same current state (because remote state means they're both reading the same, unlocked file). Both plans compute "this resource doesn't exist yet, I need to create it." Both applies proceed — genuinely believing, correctly at the moment they read state, that they're the only one creating this resource. What happens next depends on the resource and the cloud provider's own behavior: one `apply` might succeed and the other fail with a naming collision or an API-level "already exists" error (the better outcome, if an annoying one) — or, worse, both could succeed if the resource type doesn't collide on a unique name, silently creating **two copies of what was meant to be one resource**, with only one of them ending up recorded in whichever state write happens to land last. The other is now an orphaned resource, running, costing money, and invisible to Terraform.

**Locking closes exactly this window.** With locking enabled (S3+DynamoDB is the classic pairing — DynamoDB's conditional writes implement the actual lock; Terraform Cloud has locking built into its shared execution model natively), the second `apply` doesn't get to start making decisions from a state file that's about to become stale mid-operation — it's blocked at the door until the first `apply` finishes and releases the lock, at which point it re-reads the now-current state and makes its decisions from reality, not from a snapshot that's already out of date.

```
Without a lock:                          With a lock:

  t=0   A reads state (no subnet)          t=0   A reads state, ACQUIRES LOCK
  t=0   B reads state (no subnet)          t=0   B tries to apply -> BLOCKED
  t=1   A applies: creates subnet                (lock held by A)
  t=1   B applies: ALSO tries to create    t=5   A finishes, RELEASES LOCK
        the same subnet -> collision or    t=5   B acquires lock, re-reads state
        silent duplicate                        (subnet now exists) -> B's plan
                                                  is correct, no collision
```

Locking is a small mechanism with an outsized consequence: it's the difference between "two people can safely work against the same infrastructure" and "two people racing against the same infrastructure, hoping the cloud API happens to reject the collision instead of silently duplicating it."

---

## Part 4: Multi-Environment State Strategy

Remote state and locking solve "many engineers, one environment." Real infrastructure usually has *several* environments — dev, staging, prod — and state strategy has to decide how those environments relate to each other, because "one Terraform config, one state file, applied everywhere" means a `terraform apply` meant for dev can, with one wrong flag or one wrong working directory, land on prod.

There are three common approaches, and each is a genuine trade-off, not a strictly-better option:

- **Separate state files per environment, via separate directories.** A `environments/dev/`, `environments/staging/`, `environments/prod/` layout, each with its own backend configuration pointing at its own state file (and often its own state bucket entirely). This is the most explicit and the hardest to get wrong by accident — you can only run `apply` against prod by being in the prod directory, pointed at the prod backend, which is a real, visible action rather than an invisible flag. The cost: more duplication across environments' `.tf` files (mitigated by sharing modules, per Session 7.3, but the environment-level wiring still exists three times).
- **Terraform workspaces.** A single configuration, with `terraform workspace select prod` (or `dev`, or `staging`) switching which named state file the *same* configuration reads and writes, without duplicating any `.tf` files at all. This is genuinely convenient — one set of files, one place to make a change that should apply to every environment — but it comes with a sharp, easy-to-hit failure mode: **the currently selected workspace is invisible in the files themselves.** An engineer who forgot they'd left their workspace selected to `prod` from an hour ago, runs `terraform apply` believing they're still in `dev`, and the blast radius is prod — with nothing in the command itself signaling the mistake. Workspaces trade explicitness for convenience, and the convenience is real, but so is the risk.
- **Separate directories with shared modules, no workspaces at all.** A middle path some teams land on: each environment gets its own directory and its own state (like the first option), but the actual resource definitions live in a shared module (Session 7.3) that each environment's directory calls with different variables — getting the explicitness of separate state without re-writing the same resource blocks three times.

```
Separate directories:            Terraform workspaces:            Separate dirs + shared module:

environments/                    main.tf (one copy)                environments/
  dev/     -> state: dev           terraform workspace              dev/      -> module call, state: dev
  staging/ -> state: staging         select dev|staging|prod         staging/  -> module call, state: staging
  prod/    -> state: prod          (same files, different            prod/     -> module call, state: prod
(most explicit, most              state depending on which          modules/
 duplication)                     workspace is CURRENTLY             app-infra/  (shared resource definitions)
                                   selected -- easy to forget)       (explicit AND low duplication)
```

**The trade-off in one sentence:** separate state files per environment (via directories) are the safest default because the blast radius of a mistake is bounded by which directory you're standing in, not by which invisible workspace happens to be selected; workspaces are the most convenient for genuinely identical environments but require real discipline (always checking `terraform workspace show` before `apply`) to avoid the "I thought I was in dev" mistake.

---

## Part 5: State File Sensitivity

A state file isn't just a map of resource IDs — it's a complete, plaintext record of every attribute Terraform knows about every resource it manages, and that routinely includes values that were never meant to be readable by everyone with access to the state store: a database password set via a resource argument, an API key passed as an environment variable to a compute resource, a generated TLS private key, a connection string with embedded credentials. Terraform doesn't redact any of this from state by default — if a `sensitive = true` attribute is merely hidden from the *CLI output* of `plan`/`apply`, it is still written to the state file in plaintext, because Terraform needs the real value to compute future diffs.

**This means the question "who can run `apply`" is not the only access-control question that matters — "who can read the state file" is an equally serious one, and it's frequently answered far more loosely.** A team that carefully gates who can run `terraform apply` against prod, while leaving the S3 bucket holding prod's state file readable by anyone in the AWS account (or committed to a Git repo with normal read access), has built a real access-control gate on one door while leaving a second door — the same secrets, readable directly out of the state file with no Terraform command at all — wide open. Concretely, this means: the state backend needs its own access control (bucket policies, not just IAM roles scoped to `terraform apply`), state should never be committed to version control, and anyone auditing "who can see our production secrets" has to include "everyone with read access to the state bucket" in that list, not just "everyone with permission to run Terraform."

---

## Part 6: A Shared "GPU Infrastructure" State File — the AI-specific version of this problem

Here's where this chapter's concerns collide directly with the kind of infrastructure this program is about. Imagine a platform team stood up a single, shared Terraform project — one state file — covering all of an organization's GPU infrastructure: the VPC everything lives in, subnets, a shared NAT gateway, the GPU node pools for a research team's training jobs, *and* the networking and load balancers in front of an inference team's production model-serving endpoints. It was convenient to build it all in one place, and for a while, it worked fine.

Then the research team needs a networking change — say, a new subnet and a route-table update to support a new training cluster in a different availability zone. They make the change in the shared config and run `apply`. The shared state file means Terraform now has to reconcile *every* resource in that one file, including the inference team's networking, even though nothing about the inference team's resources was supposed to change. A subtly wrong route-table association, or a security-group rule that Terraform decides needs to be "corrected" because of how the new subnet's CIDR block was declared, and the inference team's production networking is now broken — not because anyone touched their config directly, but because their resources shared a blast radius with someone else's change, entirely by virtue of living in the same state file.

**This is exactly the argument for breaking one giant state file into smaller, purpose-scoped state files.** If the research team's GPU node pools and the inference team's serving networking lived in *separate* Terraform configurations with separate state (sharing a common network module, per Session 7.3, rather than a common state file), the research team's subnet change would have its own, contained blast radius — its own `plan`, its own `apply`, its own lock — with no path by which it could touch a resource in the inference team's state at all. Smaller, purpose-scoped state files are the state-management equivalent of least-privilege access: each team's `apply` can only ever affect what's declared in *their* state, which is precisely the boundary a shared mega-state-file erases.

**The general principle:** state should be scoped along the same boundaries you'd want blast-radius boundaries to exist — by team, by environment, by how tightly coupled a set of resources actually is to another set — not by "whatever was convenient to declare in one Terraform run when the project started."

---

## Points to Remember

- **Local state is broken the moment more than one engineer touches the same infrastructure** — two `apply` operations working from two independently stale local state files have no way to know about each other, and can duplicate, corrupt, or silently drop resources.
- **Remote state backends (an S3 bucket, Terraform Cloud) fix the "diverging truth" problem** by giving every engineer's Terraform one shared, versioned, durable location to read and write state from — but remote state alone does not stop two `apply` operations from starting at the same instant.
- **State locking closes that remaining window** — an `apply` acquires a lock before it starts, and any other `apply` against the same state key has to wait until the lock is released, so nobody makes decisions from a state file that's about to become stale mid-operation. Without it, two applies can both believe they're creating the same resource, and one either fails with a collision or — worse — both succeed and silently duplicate it.
- **Multi-environment strategy is a real trade-off, not a solved question:** separate state files per environment (via separate directories) bound a mistake's blast radius to whichever directory you're standing in, the safest default; Terraform workspaces are convenient (one set of files, no duplication) but the currently-selected workspace is invisible in the files themselves, making "I thought I was in dev" an easy, real mistake.
- **A state file is a plaintext record of every resource attribute Terraform knows, secrets included** — `sensitive = true` hides a value from CLI output, not from the state file itself — so who can *read* the state store is as serious an access-control question as who can run `apply`, and is frequently guarded far more loosely.
- **Purpose-scoped state files bound blast radius** — a shared "GPU infrastructure" state file spanning a research team's training networking and an inference team's serving networking means a change intended for one can corrupt the other purely by sharing a state file; splitting state along real team/ownership boundaries is the fix, the same way least-privilege access scopes what any one actor can affect.
- **The Core/Pro framing applies here too:** understanding why local state fails a team, and what locking specifically prevents, is Core-path fluency; designing a full state-splitting strategy for a multi-team AI-infrastructure org — which resources belong in which state file, where the ownership boundaries are, and what a locking/access-control policy should look like around each — is the architect-level extension.

---

## Quick Check: Fill in the Blanks

1. Terraform's state file maps the resources declared in your `.tf` files to the __________ infrastructure it has already created.
2. Storing the state file in one shared, versioned location — such as an S3 bucket or Terraform Cloud — instead of on individual laptops, is called a __________ backend.
3. The mechanism that prevents two `apply` operations from starting at the same instant against the same state, by making the second one wait until the first releases it, is called state __________.
4. A Terraform workspace's biggest risk is that the currently selected workspace is __________ in the configuration files themselves, making it easy to `apply` against the wrong environment by mistake.
5. Even when an attribute is marked `sensitive = true`, its real value is still written to the state file in __________, because Terraform needs it to compute future diffs.

**Answers:** 1. real (actual) — 2. remote state — 3. locking — 4. invisible — 5. plaintext

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-07/session-7.4-quiz.md`](../../assessments/quizzes/week-07/session-7.4-quiz.md) · Answer key: [`assessments/answer-keys/week-07/session-7.4-quiz-answers.md`](../../assessments/answer-keys/week-07/session-7.4-quiz-answers.md)

Interview-style questions for this topic are in the site's interactive interview-questions page for this session.

## Core path — guided activity

**Build a State-Locking Simulator.** You'll be given a sequence of `apply` attempts — each with a username, a target state key, a start timestamp, and a duration — and your job is to implement a simple locking algorithm that determines, for each attempt, whether it acquires the lock immediately, has to wait for another attempt's lock to release, or should be reported as a would-be collision if locking weren't in place at all. Full instructions: [`codebase/exercises/week-07/session-7.4/`](../../codebase/exercises/week-07/session-7.4/).

## Pro path — extended challenge

Design a full state-splitting strategy for a shared, multi-team AI-infrastructure organization: which resources belong in which state file, where the ownership boundaries between teams should sit, and what a locking and access-control policy should look like for each resulting state file — including who can `apply` versus who can merely read state, and how a change that legitimately needs to touch two teams' boundaries (a shared VPC, for instance) should be coordinated without collapsing back into one giant state file.

## What's next

Session 7.5 — **Provisioning GPU Clusters & Cost-Aware IaC** — takes the disciplined state practices this chapter builds and applies them to the actual resources an AI platform team provisions most: GPU node pools, spot instances, GPU quota requests, and the tagging strategy that makes cost attribution possible across all of it.
