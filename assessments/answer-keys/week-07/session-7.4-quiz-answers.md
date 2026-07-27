# Session 7.4 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

A local state file is only ever a snapshot of what one engineer's Terraform believed was true the last time they ran it. There is no mechanism by which two independently-held local copies can stay in sync, and Terraform has no way to detect that a second engineer is working from a state that's already gone stale because someone else applied a change. A, C, and D are all false statements — Terraform runs fine locally for a single user, local state doesn't spontaneously corrupt, and no paid product is required to run `apply` more than once.

---

**2. Grading guidance — look for:**

- **Remote state backend** fixes the "diverging truth" problem: everyone reads and writes the *same* state file (in S3, Terraform Cloud, etc.) instead of independent local copies, so there's exactly one current state rather than N potentially-different ones.
- **State locking** fixes a separate problem: even with everyone reading/writing the same remote file, nothing stops two `apply` operations from starting at the same instant, both reading the same (soon-to-be-stale) state, and both making decisions as if they were the only one acting.
- **Why one without the other still fails:** remote state without locking still allows two concurrent applies to race — both correctly read one shared "truth" at the start, but that truth changes mid-operation without either one knowing, producing the same class of collision/duplication problem local state has, just with one shared file involved instead of two local ones.

Full credit requires clearly distinguishing the two mechanisms and explaining why remote state alone doesn't eliminate a race condition.

---

**3. Answer:**

Both applies compute their plan from the same starting state (no subnet exists yet) and both proceed to create the subnet, because neither is blocked from starting or informed that the other is also acting. What happens depends on the cloud provider and the subnet naming: one apply may succeed and the other fail with a naming/CIDR collision (the "better" bad outcome), or — if nothing about the resource forces a naming collision — both could succeed, creating two subnets where one was intended, with only one recorded in whichever state write lands last; the other becomes an orphaned resource that Terraform no longer tracks.

With state locking, the first `apply` to start acquires a lock on that state key before proceeding. The second `apply` is blocked from starting its own operation until the first finishes and releases the lock — at which point it re-reads the now-current state (subnet already exists) and produces a correct plan (no-op, or a legitimate diff) instead of a stale, colliding one.

Grading guidance: full credit requires describing the concrete duplication/collision risk without locking, and the specific mechanism (blocking until lock release, then re-reading current state) that locking provides.

---

**4. Answer: C**

Workspaces are convenient — one set of configuration files serving every environment — but the actual danger is that which workspace (dev/staging/prod) is currently selected lives in local Terraform CLI state, not in anything visible in the `.tf` files themselves. An engineer can easily forget they left their workspace selected to `prod` and run an `apply` intended for `dev`, with nothing in the command or the files signaling the mistake before it's too late. A, B, and D are all false — workspaces do support remote backends, they explicitly avoid needing a separate file per environment (that's their whole appeal), and locking works the same regardless of which workspace-selection strategy is in use.

---

**5. Grading guidance — look for:**

- The core point: a Terraform state file is a **complete, plaintext record of every attribute** Terraform knows about every managed resource — including values that are supposed to be secret, such as database passwords, API keys, or generated private keys set via resource arguments.
- `sensitive = true` only hides a value from **CLI output** (`plan`/`apply` display); it does not remove it from the state file, which still needs the real value to compute future diffs.
- Therefore, gating who can run `apply` controls one path to those secrets, but anyone with **read access to the state store itself** (the S3 bucket, in this scenario) can read the same secrets directly, with no Terraform command involved at all — a second access-control question ("who can read state") that's just as serious as the first ("who can apply") and, in this scenario, is being left wide open.

Full credit requires naming what's actually in the state file (plaintext secrets included) and explaining that read access to the state store is a distinct, equally serious access-control surface from apply access.

---

**6. Grading guidance**

- **How it breaks:** because both teams' resources live in one shared state file, any `apply` touching that state has to reconcile Terraform's plan against *every* resource declared in it — not just the ones the engineer intended to change. A subnet or route-table change made for the research team's training cluster can cause Terraform to recompute or "correct" something related in the inference team's networking (a route-table association, a security-group rule affected by the new CIDR block, etc.) purely because it shares the same state file and the same `apply` operation, even though nobody touched the inference team's configuration directly.
- **The fix:** split the shared state into separate, purpose-scoped state files along real ownership boundaries — one state file (and one set of applies/locks) for the research team's GPU training infrastructure, a separate one for the inference team's serving networking — sharing a common Terraform *module* for anything genuinely shared (per Session 7.3) rather than a common *state file*. This bounds each team's blast radius to only the resources declared in their own state, so a research-team change has no path to touch a resource that only exists in the inference team's state.

Full credit requires a concrete explanation of the shared-blast-radius mechanism (not just "state got corrupted") and naming state-splitting by ownership boundary (with shared modules, not shared state) as the fix.
