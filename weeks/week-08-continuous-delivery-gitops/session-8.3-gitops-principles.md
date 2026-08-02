# Session 8.3: GitOps Principles

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 7.1 made the case for Infrastructure as Code: write down what infrastructure is *supposed* to look like, in a file, checked into version control, and treat that file — not the console, not a person's memory — as the single source of truth. It defined **drift** as the gap between that declared state and whatever's actually live, and it had you build a detector that compares the two, once, by hand, roughly monthly.

This chapter takes that exact idea — declared state vs. observed state, drift, reconciliation — and applies it to a narrower, more urgent question than "does our infrastructure match what we said it should be." **GitOps** asks: does what's actually *running in the cluster right now* — which container images, which versions, how many replicas — match what a Git repository says should be running? It's the same declared-vs-observed comparison Session 7.1 built, but continuous instead of periodic, automatic instead of manual, and about deployment and runtime state instead of infrastructure provisioning. Session 8.1 drew the line between CI and CD; Session 8.2 covered how traffic actually moves between versions during a release. GitOps is the answer to a question neither of those sessions addressed: once a release strategy decides what should be running, what actually keeps it that way, continuously, without anyone watching?

---

## Part 1: What GitOps Actually Is

### The same idea, one layer up

Recall Session 7.1's core distinction precisely, because this chapter reuses it on purpose: **declared state** is a specification of what should exist, checked into version control; **observed state** is what's actually live right now, as reported by the real system; **drift** is the gap between the two. Session 7.1 applied that to infrastructure — VPCs, subnets, security groups, GPU node pools. GitOps applies the identical framework to *deployments* — which container images are running, at which versions, with how many replicas, in which namespaces.

**GitOps** is the practice of storing that declared deployment state in a Git repository — a set of Kubernetes manifests, a Helm chart's values, a Kustomize overlay — and running an **agent** (a piece of software living *inside* the cluster, not outside it) whose entire job is to continuously compare Git's declared state against the cluster's observed state and reconcile any difference it finds, automatically, without a human triggering that comparison. ArgoCD and Flux (Session 8.4 covers both directly) are the two tools nearly every team reaches for to be that agent.

<div class="what-is">
<span class="label">What is... reconciliation, precisely?</span>
Reconciliation is the act of comparing declared state against observed state and taking whatever action closes the gap — creating what's declared but missing, updating what's declared but different, and (in a strict GitOps setup) removing what's running but not declared anywhere in Git at all. Session 7.1's drift detector performed half of this: it found the gap and reported it, but a human had to decide what to do next. A GitOps agent performs the whole loop itself — find the gap, act on it, and do this again on a short interval, forever, without anyone deciding "let's go check now."
</div>

### Continuous and automatic, not periodic and manual

The word "continuous" is doing real work here, and it's the specific thing that separates GitOps from Session 7.1's approach applied to deployment. A drift check that runs once a month is enormously better than nothing — but between checks, a manual `kubectl edit` during an incident, a rollback nobody wrote back into Git, or a deployment scaled up by hand during a traffic spike can all sit un-reconciled for weeks. A GitOps agent runs its comparison loop every few seconds to a few minutes, continuously, for as long as the cluster exists. The moment something drifts — someone runs `kubectl scale` directly against the cluster, or an old rollback never got captured back into Git — the agent notices on its very next pass and reconciles it back to what's declared, typically within moments, not at the next scheduled review.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>GitOps applies Session 7.1's declared-state/observed-state/drift framework to deployment and runtime state specifically — which images and versions are actually running — not infrastructure provisioning.</li>
<li>A GitOps agent runs inside the cluster and performs the whole reconciliation loop itself: find the gap between Git and the cluster, act on it, and repeat continuously, without a human triggering the comparison.</li>
<li>"Continuous" is the operative difference from Session 7.1's periodic manual drift check — reconciliation happens on every loop, typically seconds to minutes apart, not once a month.</li>
</ul>
</div>

---

## Part 2: Push-Based vs. Pull-Based Deployment

### The distinction that matters more than "it's declarative"

Everything in Part 1 explains *what* GitOps does, but the single most important practical argument for GitOps isn't about declarative state at all — it's about **who holds the credentials that can change your cluster**, and that comes down to a sharp architectural split between two ways any deployment pipeline can be built.

**Push-based deployment** is what nearly every CI/CD pipeline does by default: a pipeline running *outside* the cluster — on a CI runner, a build server — has been handed credentials to the cluster (a kubeconfig, a service-account token with broad permissions) and runs `kubectl apply` (or an equivalent) *against* the cluster from that external system. This is what Session 8.1's "Friday Deploy Nobody Reviewed" story described mechanically: `docker push` immediately followed by `kubectl apply`, executed by the pipeline itself.

**Pull-based deployment — GitOps — inverts who initiates the change entirely.** An agent running *inside* the cluster holds read-only credentials to a Git repository, nothing more, and *pulls* whatever's declared there, applying it to the cluster itself, from the inside. The cluster's own credentials never leave the cluster. Nothing external is ever handed the ability to write to the cluster at all.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">push-vs-pull.txt</span>
</div>
<pre><code>PUSH-BASED (most CI/CD pipelines, by default):
  CI pipeline (OUTSIDE the cluster)
    -- holds: cluster-admin-like kubeconfig / service-account token
    -- runs: kubectl apply, FROM the pipeline, AGAINST the cluster
    -- attack surface: every system that can trigger a pipeline run,
       every credential the pipeline stores, standing and permanent

PULL-BASED (GitOps -- ArgoCD, Flux):
  Agent (INSIDE the cluster)
    -- holds: read-only credentials to a GIT REPOSITORY, nothing more
    -- runs: git pull, then applies the change ITSELF, from the inside
    -- the cluster's write credentials NEVER leave the cluster at all
    -- attack surface: whatever can get READ+MERGE access to a
       reviewable, revertable Git repo -- a much smaller, much more
       visible target than a live cluster-admin credential</code></pre>
</div>

### Why this shrinks the attack surface so dramatically

A push-based pipeline needs standing, broad, cluster-admin-like credentials sitting in a CI system, permanently, because it has no way to know in advance exactly when the next deploy will happen — so the credential has to be valid at all times. That is a large, constant attack surface: anyone who compromises the CI system, a build script, a third-party CI plugin, or a leaked environment variable inherits the ability to push *anything* directly to production, immediately, using credentials that were never scoped to "this one deploy" — they were scoped to "any deploy, at any time."

A pull-based GitOps setup never hands out cluster credentials externally at all. The worst a compromised external credential can do is gain access to the Git repository itself — and a Git repository is reviewable (a malicious commit still has to go somewhere visible, as a diff, with an author), revertable (`git revert` undoes it as fast as it happened), and typically protected by branch rules and required reviewers, none of which apply to a raw `kubectl apply` executed directly against a live cluster. The cluster's own credentials — the ones that can actually change what's running — never left the cluster to begin with.

<div class="real-world">
<span class="label">The Leaked CI Credential, Two Ways</span>
A CI pipeline's deploy credential leaks — a misconfigured log line prints it, a compromised dependency exfiltrates it, doesn't matter how. In a <strong>push-based</strong> setup, that credential is a live kubeconfig with standing write access to the production cluster. An attacker uses it to run <code>kubectl apply</code> directly against production, deploying a malicious image. There is no trace of this anywhere in Git — the change never touched a repository at all, it went straight from the attacker's terminal to the cluster, and the only way anyone finds out is by noticing the cluster is doing something it shouldn't, after the fact.<br><br>
In a <strong>pull-based GitOps</strong> setup, the leaked credential is, at most, read access to a Git repository — the pipeline was never handed cluster credentials in the first place, because it never needed them; the in-cluster agent holds those. If the leaked credential somehow also included write access to the deploy repo, the attacker's only path to changing the cluster is a Git commit — which is reviewable before merge if branch protection requires it, and even if it merges, it's a specific commit, by a specific author, at a specific time, sitting in <code>git log</code> forever, revertable with one command. The same leak that's an untraceable production compromise under push becomes, at worst, a visible and reversible incident under pull.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Push-based deployment means a pipeline outside the cluster holds standing cluster-write credentials and runs <code>kubectl apply</code> against the cluster itself — a large, permanent attack surface.</li>
<li>Pull-based (GitOps) deployment means an agent inside the cluster holds read-only Git credentials and applies changes itself — the cluster's write credentials never leave the cluster at all.</li>
<li>This is the strongest practical argument for GitOps beyond "it's declarative": a compromised push credential can deploy anything to prod with zero trace, while a compromised pull-side credential is limited to a reviewable, revertable Git commit at worst.</li>
</ul>
</div>

---

## Part 3: The Four GitOps Principles

The ideas in Parts 1 and 2 aren't informal folklore — the [OpenGitOps](https://opengitops.dev) working group formalized them into four principles that define what "doing GitOps" actually means, precisely enough to tell a real GitOps setup apart from "we also keep our YAML in a repo somewhere."

1. **Declarative.** The desired state of the system is expressed declaratively — a specification of *what* should exist (this deployment, this image version, this many replicas), not a script describing *how* to get there. This is exactly Session 7.1's declarative-vs-imperative distinction, applied to Kubernetes manifests instead of Terraform resources.
2. **Versioned and Immutable.** The desired state is stored in a way that enforces versioning and immutability — in practice, Git. This buys a complete, permanent audit trail for free: every change to what's supposed to be running is a commit, with an author, a timestamp, and a diff, and rolling back to any prior state is `git revert`, not a reconstruction project.
3. **Pulled Automatically.** Software agents automatically pull the desired state declarations from the source — this is Part 2's pull-based architecture, stated as a principle rather than an implementation detail. Nothing external pushes changes into the cluster; the cluster's own agent retrieves them.
4. **Continuously Reconciled.** Software agents continuously observe actual system state and attempt to apply the desired state, correcting drift automatically as it's detected — not on a schedule, not when someone remembers to check, but as an ongoing loop for as long as the system runs.

<div class="what-is">
<span class="label">What is... OpenGitOps, precisely?</span>
OpenGitOps is a CNCF-affiliated working group whose main contribution is a small, precise, tool-agnostic definition of these four principles — deliberately vendor-neutral, so "is this actually GitOps" has a real answer independent of whether you're using ArgoCD, Flux, or something else entirely. It matters here because "GitOps" gets used loosely in the industry to mean "we keep some config in a repo" — a claim that can be true while still missing principle 3 or 4 entirely (config that's versioned but pushed by CI, or pulled but only reconciled when someone remembers to run a script, isn't GitOps by this definition, even if it feels adjacent).
</div>

None of these four principles is optional in practice — dropping any one of them breaks the property that makes the other three valuable together. Declarative state that isn't versioned has no audit trail. Versioned state that's pushed rather than pulled reintroduces Part 2's standing-credential attack surface. Automatically pulled state that isn't continuously reconciled degrades back into Session 7.1's periodic check, drifting silently between reconciliation passes. All four together are what make the specific claim "what's running matches Git, continuously, provably" actually true rather than aspirational.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>OpenGitOps defines four principles precisely: Declarative (state expressed as a specification, not a script), Versioned and Immutable (stored in Git — full audit trail, instant rollback via revert), Pulled Automatically (agents retrieve state themselves, nothing pushes in), and Continuously Reconciled (drift corrected on an ongoing loop, not a schedule).</li>
<li>These principles exist to make "GitOps" a precise, checkable claim rather than a loose synonym for "we keep config in a repo somewhere."</li>
<li>All four principles depend on each other — dropping any one undermines the value the other three provide together.</li>
</ul>
</div>

---

## Part 4: Why This Matters More for AI Infrastructure

Everything above applies to any Kubernetes-based deployment, but three things about serving models specifically raise the value of GitOps beyond what it's worth for a typical stateless web service.

- **"What was actually serving production at a specific moment" becomes a literal Git question, not an archaeology project.** For a typical incident, "what version was live when the customer complained" might be answerable from logs or a deploy dashboard with some effort. For a model that gave a customer a bad answer at 3pm last Tuesday, the equivalent question — which exact checkpoint, which exact prompt template, which exact model-serving configuration was actually running at that moment — is precisely the kind of thing that's easy to lose track of under push-based deployment, where "what's live" is only ever an inference from the most recent successful pipeline run. Under GitOps, it's `git log` and `git blame` on the deployment manifest: an exact commit, an exact timestamp, an exact author, no reconstruction required.
- **The audit trail compliance and safety review demand for AI systems is satisfied automatically, not maintained by hand.** Serious model deployments increasingly need to answer "who approved deploying which model version, and when" as a standing compliance or safety requirement, not a one-off investigation. Under push-based deployment, that answer lives wherever someone remembered to write it down — a deploy ticket, a Slack message, a wiki page that goes stale. Under GitOps, it's Git's own history: a required-reviewer rule on the deploy repository means the approval *is* the merged pull request, and the audit trail is a structural side effect of how the system works, not a separate process someone has to remember to maintain.
- **Continuous drift correction matters more when "drift" means which model is actually serving live traffic.** Session 7.1's example — a security group opened during an incident and never closed — is a real risk, but a misconfigured security group sitting un-reconciled for a month is a narrower, more contained problem than a model silently continuing to serve an old, possibly-regressed checkpoint because a manual rollback during an incident never got written back into Git. The stakes of "drift persists until someone happens to notice" scale directly with how consequential the thing that's drifted actually is — and "which model is answering real users right now" is about as consequential as deployment drift gets.

<details>
<summary>Go Deeper: does GitOps replace the evaluation gate from Session 8.1?</summary>
<p>
No — they solve different problems, and a mature model-serving pipeline needs both. Session 8.1's evaluation gate answers "should this new model version be promoted at all" — a quality judgment made once, before the change reaches Git. GitOps answers a completely different question: "once a version has been declared in Git as what should be running, does the cluster actually match that, continuously, for as long as it's declared." A model that passed its evaluation gate and got merged into the deploy repo can still drift out of sync with the cluster the same way any deployment can — an agent crashing mid-reconciliation, a manual `kubectl edit` during an incident that never got reverted. GitOps doesn't decide whether a model is good enough to deploy; it guarantees that whatever was decided is what's actually running, continuously, and that the decision itself is permanently recorded in Git's history.
</p>
</details>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>"What was serving production at a specific moment" becomes a direct <code>git log</code>/<code>git blame</code> question under GitOps, instead of reconstruction from logs or memory.</li>
<li>The audit trail — who approved deploying which model version, when — compliance and safety review often require is a structural side effect of Git's own history under GitOps, not a separate system someone has to remember to update.</li>
<li>Continuous drift correction matters more when the thing drifting is which model is actually serving live traffic, not just an infrastructure misconfiguration.</li>
</ul>
</div>

---

## Points to Remember

- **GitOps applies Session 7.1's declared-state/observed-state/drift framework specifically to deployment and runtime state** — which images and versions are actually running — not infrastructure provisioning.
- **A GitOps agent runs inside the cluster and reconciles continuously**, not on a periodic schedule — it finds drift and corrects it automatically, typically within moments of it appearing.
- **Push-based deployment means an external pipeline holds standing, broad cluster-write credentials; pull-based (GitOps) means an in-cluster agent holds only read-only Git credentials and applies changes itself** — the cluster's write credentials never leave the cluster at all.
- **This is the strongest practical argument for GitOps: attack surface.** A compromised push-based credential can deploy anything to prod with zero trace in Git; a compromised pull-side credential is limited, at worst, to a reviewable, revertable Git commit.
- **The four OpenGitOps principles — Declarative, Versioned and Immutable, Pulled Automatically, Continuously Reconciled — define what "doing GitOps" precisely means**, and depend on each other; dropping any one undermines the value of the rest.
- **For AI infrastructure specifically: "what was serving production at a given moment" becomes a direct Git-history question, the approval audit trail compliance demands is a structural side effect of Git rather than a separately maintained record, and continuous drift correction matters more when what's drifting is which model is actually answering real users.**
- **GitOps doesn't replace the evaluation gate from Session 8.1** — evaluation decides whether a version should be promoted at all; GitOps guarantees that whatever was decided is what's actually running, continuously, once it's declared.

---

## Quick Check: Fill in the Blanks

1. GitOps applies Session 7.1's declared-vs-observed framework specifically to __________ state — which images and versions are actually running.
2. A GitOps __________ runs inside the cluster and continuously compares declared state against observed state, correcting drift on its own.
3. In __________-based deployment, a pipeline outside the cluster holds standing credentials and runs `kubectl apply` against the cluster itself.
4. In __________-based deployment (GitOps), an in-cluster agent holds only read-only Git credentials and applies changes itself.
5. The four OpenGitOps principles are Declarative, Versioned and Immutable, Pulled Automatically, and Continuously __________.
6. Under GitOps, "what was serving production at a specific moment" becomes a direct __________ question instead of a reconstruction project.

**Answers:** 1. deployment/runtime — 2. agent — 3. Push — 4. Pull — 5. Reconciled — 6. Git (log/blame)

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.3-quiz.md`](../../assessments/quizzes/week-08/session-8.3-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.3-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"What is GitOps, precisely, and how does it relate to the declared-state/observed-state/drift framework from Infrastructure as Code?"*
2. *"Explain push-based vs. pull-based deployment. Why is the difference in credential exposure the strongest practical argument for GitOps, beyond 'it's declarative'?"*
3. *"Name and explain the four OpenGitOps principles. Why does dropping any one of them undermine the value of the other three?"*
4. *"A CI/CD pipeline's deploy credential leaks. Walk through what an attacker can actually do under a push-based setup versus a pull-based GitOps setup."*
5. *"Why does GitOps's audit trail matter more for a model deployment than for a typical stateless web service?"*

---

## Core path — guided activity

**Build a reconciliation loop simulator.** You'll write a small Python script that takes a `desired_state.json` file (the declared state a GitOps agent would read out of Git — which deployments should exist, which image, how many replicas) and a `cluster_state.json` file (the observed state — a snapshot of what's actually running, deliberately drifted) and computes exactly what a real GitOps agent would do about every difference: CREATE, UPDATE, DELETE, or leave alone. Full instructions: [`codebase/exercises/week-08/session-8.3/`](../../codebase/exercises/week-08/session-8.3/).

## Pro path — extended challenge

You'll design the **RBAC and repository-structure policy for a multi-team GitOps setup sharing one cluster** — deciding who can merge to which paths in the deploy repository, what requires a second approver, and specifically how a model-version promotion to production should be gated in the Git workflow itself rather than bolted on as a separate manual process. Full instructions: [`chapters/session-8-3-gitops-principles/project/index.html`](../../chapters/session-8-3-gitops-principles/project/index.html).

## What's next

Session 8.4 — **ArgoCD & Flux in Practice** — takes everything this chapter argued for in the abstract and hands you the two tools nearly every team actually uses to run a GitOps agent: how each one structures a Git repository, what the reconciliation loop actually looks like in each tool's UI and logs, and the practical trade-offs between them.
