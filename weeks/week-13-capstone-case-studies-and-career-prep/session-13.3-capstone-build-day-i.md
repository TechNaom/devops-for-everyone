# Session 13.3: Capstone Build Day I

**Week:** 13 — Capstone, Case Studies & Career Prep
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Session 13.1 scoped `corvus-desk` and Session 13.2's case study forced a real decision about its autoscaling policy before anything got built. This is where the actual building starts — M1 (a core retrieval service, provisioned and deployed reproducibly) and M2 (a bounded agent tool-use layer), the first two of the four milestones from Session 13.1's Definition of Done. A build day is not a coding tutorial: it's the discipline of taking a scoped, justified design and turning it into something that runs, is reproducible from a clean state, and can be checked against a numeric acceptance bar — not "it worked when I ran it once on my laptop." This chapter walks through a full worked reference build for both milestones, and a worked failure mode showing exactly what happens to a team that treats "it's deployed" as good enough without the reproducibility discipline behind it.

---

## Part 1: What a Build Day Actually Means

### Reference build, not tutorial

A **reference build** is a worked, complete example of a milestone done correctly — every artifact you'd need to reproduce it, not a narrated walkthrough with steps left as an exercise. This chapter gives you `corvus-desk`'s own M1 and M2 reference build in full, the same way Session 12.1's lesson gave you `atlas-freight`'s registry auditor in full: not so you copy it verbatim into your own capstone, but so you have a concrete, checkable standard to build your own version against.

**Core path**: use this session's reference build as a direct template — adapt the Dockerfile, the Terraform module, the GitOps manifests, and the tool-allowlist pattern to your own capstone's specifics. **Pro path**: don't just adapt it — find at least one place where the reference build's choice was a trade-off (a specific base image, a specific HPA metric from Session 13.2's own policy, a specific tool-allowlist enforcement point) and be ready to defend a different choice if your own capstone's constraints justify one.

<div class="what-is">
<span class="label">What is... "reproducible from a clean state," precisely?</span>
A deployment is reproducible from a clean state if, starting from nothing — no existing cluster, no manually-set configuration, no tribal knowledge — running the same fixed sequence of commands (`terraform apply`, then a GitOps sync) produces the identical running system every time. This is the same discipline Session 7.1 introduced as the core argument for Infrastructure as Code: drift, the gap between what's actually running and what anyone can account for, is what "reproducible from a clean state" is specifically designed to make impossible. If reproducing your environment requires a person who remembers what they clicked, it isn't reproducible — it's a story.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A reference build is a complete, worked example of a milestone done correctly — a concrete standard to check your own build against, not a copy-paste template.</li>
<li>Reproducible from a clean state means the same fixed command sequence produces the identical running system every time, with no step that depends on someone's memory.</li>
<li>Core path: adapt the reference build directly. Pro path: identify a real trade-off in the reference build's choices and be ready to defend an alternative.</li>
</ul>
</div>

---

## Part 2: M1 Reference Build — Core Service, Provisioned and Deployed

### The four artifacts

M1's acceptance bar (Session 13.1): retrieval recall@5 ≥ 0.8 on a 15-query golden set, and a fresh `terraform apply` + GitOps sync reproduces the whole environment from a clean state. Four artifacts make that possible together — each one doing a job the others can't substitute for.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">Dockerfile</span>
</div>
<pre><code>FROM python:3.12-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim
RUN useradd -m -u 10001 corvus
WORKDIR /app
COPY --from=build /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY src/ ./src/
USER corvus
EXPOSE 8080
CMD ["python", "src/serve.py"]</code></pre>
</div>

This is a direct application of Session 4.2's multi-stage-build and layer-caching discipline and Session 4.3's non-root-user security baseline — nothing new, just applied to `corvus-desk`'s specific retrieval service.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">main.tf (excerpt)</span>
</div>
<pre><code>resource "kubernetes_namespace" "corvus_desk" {
  metadata {
    name   = "corvus-desk"
    labels = { cost_center = "support-platform" }  # Week 7.5 cost tagging
  }
}

resource "google_container_node_pool" "gpu_pool" {
  name       = "corvus-desk-gpu-pool"
  cluster    = var.cluster_name
  node_count = 2
  node_config {
    machine_type = "g2-standard-8"
    guest_accelerator {
      type  = "nvidia-l4"
      count = 1
    }
    labels = { workload = "corvus-desk-inference" }
  }
}</code></pre>
</div>

The cluster and node pool are provisioned via Terraform (Week 7), tagged for cost attribution from the start rather than retrofitted later (a lesson this week's Session 13.4 case study reinforces from the opposite direction). The GitOps layer (Week 8) then owns everything above the infrastructure line:

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">argocd-application.yaml</span>
</div>
<pre><code>apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: corvus-desk
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/corvus-labs/corvus-desk-manifests
    targetRevision: main
    path: overlays/production
  destination:
    server: https://kubernetes.default.svc
    namespace: corvus-desk
  syncPolicy:
    automated:
      selfHeal: true
      prune: true</code></pre>
</div>

`selfHeal: true` is doing real work here, not decoration: it's the mechanism that makes drift structurally impossible rather than just discouraged — if anyone manually edits a live resource, ArgoCD reverts it back to what's declared in Git on its next reconciliation pass, the same discipline Session 8.3 built GitOps's whole argument around.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>M1's four artifacts: a multi-stage, non-root Dockerfile; a Terraform module provisioning the cluster and GPU node pool with cost-attribution tags; K8s manifests; and an ArgoCD Application with self-healing sync.</li>
<li>`selfHeal: true` makes drift structurally impossible, not just discouraged — a manual edit gets reverted automatically on the next reconciliation pass.</li>
<li>Cost-attribution tags are applied at provisioning time, not retrofitted later — a design choice this week's Session 13.4 case study reinforces from the failure side.</li>
</ul>
</div>

---

## Part 3: M2 Reference Build — Agent Tool-Use, Bounded

### Why "the model can call a tool" isn't the hard part

The hard part of M2 isn't wiring up a function call — it's guaranteeing the model *cannot* call anything outside an explicit allowlist, even under an adversarial or malformed prompt. This is the infrastructure-layer half of Session 11.4's prompt-injection material, applied directly: the application team decides what the assistant is *supposed* to do; the infrastructure layer enforces what it's *allowed* to do, regardless of what the model itself decides to attempt.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">tool_gateway.py (excerpt)</span>
</div>
<pre><code>ALLOWED_TOOLS = {"get_account_status"}

def dispatch_tool_call(tool_name: str, args: dict) -> dict:
    if tool_name not in ALLOWED_TOOLS:
        log_blocked_call(tool_name, args)  # every attempt logged, allowed or not
        raise ToolNotAllowedError(f"'{tool_name}' is not in the allowlist")
    return TOOL_IMPLEMENTATIONS[tool_name](**args)</code></pre>
</div>

The allowlist check happens at the **gateway**, not inside the model's own reasoning — the model can propose any tool name it wants (including ones it was never told about), and the infrastructure layer is what actually decides whether the call executes. This is the difference between "the prompt tells the model not to do X" (application-layer, advisory) and "the infrastructure physically cannot execute X" (infrastructure-layer, enforced) that Session 11.4 spent a full chapter building out — M2's acceptance bar (10 scenario prompts, zero out-of-allowlist tool-call *attempts*) exists specifically to prove the enforcement point works, not just the happy path.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>M2's hard part isn't wiring a tool call — it's guaranteeing the model can't call anything outside an explicit allowlist, even under an adversarial or malformed prompt.</li>
<li>The allowlist check happens at the gateway, not inside the model's own reasoning — infrastructure-layer enforcement, not application-layer suggestion, per Session 11.4.</li>
<li>Every tool-call attempt gets logged, allowed or blocked, so M2's acceptance bar (zero out-of-allowlist attempts across 10 scenarios) is something you can actually verify, not just assume.</li>
</ul>
</div>

---

## Part 4: The Failure Mode — a Corvus-Desk Team That Skipped the Discipline

### What happens without it

A separate corvus-desk build attempt — run by a two-person team working faster than this chapter's reference build, on purpose — decided GitOps felt like overhead for a "quick capstone" and deployed straight to the cluster with `kubectl apply`, editing live resources by hand when something needed a quick fix during testing. By the end of their build day, they had **three different versions of the deployment's environment variables live across what they believed were three identical replicas** — one had been hand-patched to fix a bug, the fix was never written back to any manifest, and nobody could say which of the three configurations was actually "correct." When it came time to demo M1's reproducibility bar — a fresh `terraform apply` plus GitOps sync from a clean state — **there was no GitOps sync to run**, and reconstructing what was actually supposed to be running took **45 minutes** of diffing live pod configs against half-remembered fixes, eating directly into the time budgeted for M2.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">gitops-skip-vs-reference-build.txt</span>
</div>
<pre><code>SKIPPED GITOPS (kubectl apply + manual hotfixes):
  live replica configs:           3 different versions, none written back
  "reproducible from clean state" check:  fails -- no GitOps source of truth
  time lost reconstructing state: 45 minutes, cut directly into M2's budget

THIS CHAPTER'S REFERENCE BUILD (Terraform + GitOps, selfHeal: true):
  live replica configs:           1 version, matches Git exactly
  "reproducible from clean state" check:  passes -- terraform apply + sync
  time lost reconstructing state: 0 minutes -- there's nothing to reconstruct</code></pre>
</div>

<details class="go-deeper">
<summary>Go Deeper: isn't GitOps genuinely slower for a fast, one-off capstone fix?</summary>
<p>
In the single moment of making a hotfix, yes — <code>kubectl apply</code> is faster than committing, pushing, and waiting for a sync. But that comparison only counts the cost paid once, at fix time, and ignores the cost paid every time afterward that anyone needs to know what's actually running — which is exactly the same "cost isn't paid at the easy step, it's paid at the accounting step" pattern Session 12.1's atlas-freight incident built its entire argument around, just one layer up (deployment state instead of model state). A two-person team skipping GitOps for a handful of live hotfixes isn't saving real time; it's deferring the cost to the exact moment (a demo, an incident, a fresh environment build) when paying it is most expensive.
</p>
</details>

### How this connects to M1 and M2 together

This isn't a hypothetical caution — it's the direct argument for why M1's acceptance bar requires *both* the recall number *and* the reproducibility check, not just one. A team can hit the recall@5 number with a hand-patched, undocumented deployment; that's not M1 done, because the moment anyone needs to rebuild the environment (a demo, Session 13.4's observability work sitting on top of it, Session 13.6's eval-gate dry run), the undocumented state becomes the actual blocker. **Pro path**: when you build your own M1 and M2, treat the reproducibility check as seriously as the functional one — run the "delete everything and rebuild from `terraform apply` + GitOps sync" test yourself before you consider the milestone done, the same way this chapter's reference build was actually verified.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A team that skipped GitOps for "quick" hand-patches ended up with 3 different live configurations and no way to say which was correct — 45 minutes lost reconstructing state, cutting directly into M2's time budget.</li>
<li>The cost of skipping GitOps isn't paid at fix time, it's deferred to the moment someone needs to rebuild or account for what's actually running — the same pattern as Session 12.1's atlas-freight incident, one layer up.</li>
<li>M1's acceptance bar requires both the functional check (recall@5) and the reproducibility check — hitting one without the other isn't M1 done.</li>
</ul>
</div>

---

## Points to Remember

- **A reference build is a complete, worked example** — a checkable standard, not a copy-paste template — and this chapter's is corvus-desk's own M1 and M2, done in full.
- **Reproducible from a clean state** means the same fixed command sequence (`terraform apply` + GitOps sync) produces the identical running system every time, with no step depending on anyone's memory.
- **M1's four artifacts**: a multi-stage non-root Dockerfile, a Terraform module with cost-attribution tags, K8s manifests, and a self-healing ArgoCD Application.
- **M2's hard part is enforcement, not wiring**: the tool-call allowlist check happens at the gateway, not inside the model's reasoning, so it holds even under an adversarial or malformed prompt.
- **The failure mode**: a team that skipped GitOps for quick hand-patches ended up with 3 different live configs and 45 minutes lost reconstructing state, right when M1's reproducibility check needed to run.
- **The cost of skipping the discipline isn't paid at fix time** — it's deferred to the exact moment (a demo, an incident, a rebuild) when paying it is most expensive, the same pattern Session 12.1's atlas-freight incident showed at the model-lifecycle layer.

---

## Quick Check: Fill in the Blanks

1. A deployment is reproducible from a __________ state if the same fixed command sequence produces the identical running system every time.
2. In the ArgoCD Application manifest, __________: true is what makes drift structurally impossible rather than just discouraged.
3. M2's tool-call allowlist check happens at the __________, not inside the model's own reasoning.
4. The team that skipped GitOps ended up with __________ different live configurations across what they believed were identical replicas.
5. Reconstructing what was actually running took __________ minutes, cutting directly into M2's time budget.
6. M1's acceptance bar requires both the functional recall@5 check and the __________ check.
7. Cost-attribution tags should be applied at __________ time, not retrofitted later.

**Answers:** 1. clean — 2. selfHeal — 3. gateway — 4. 3 (three) — 5. 45 — 6. reproducibility — 7. provisioning

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-13/session-13.3-quiz.md`](../../assessments/quizzes/week-13/session-13.3-quiz.md) · Answer key: [`assessments/answer-keys/week-13/session-13.3-quiz-answers.md`](../../assessments/answer-keys/week-13/session-13.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"What does 'reproducible from a clean state' actually mean, and how would you verify it rather than just assume it?"*
2. *"Walk through the four artifacts a containerized, IaC-provisioned, GitOps-deployed service actually needs."*
3. *"Why does enforcing a tool-call allowlist at the infrastructure layer matter more than instructing the model not to call disallowed tools?"*
4. *"A team skipped GitOps 'to move faster' and ended up worse off. Explain specifically why, using numbers."*
5. *"How would you design a milestone's acceptance criteria to catch both a functional gap and a reproducibility gap?"*

---

## Core path — guided activity

**Build a deployment-drift detector.** You'll write a small Python script that compares a set of "live" pod configurations against the GitOps-declared source of truth and flags any pod that's drifted, plus any declared config with no matching live pod. Full instructions: [`codebase/exercises/week-13/session-13.3/`](../../codebase/exercises/week-13/session-13.3/).

## Pro path — extended challenge

You'll build **your own capstone's M1 and M2** — a containerized service, IaC-provisioned infrastructure, a GitOps-managed deploy, and a bounded tool-use layer if your capstone includes one — and verify it against the exact "delete everything and rebuild" reproducibility test this chapter describes. Full instructions: [`chapters/session-13-3-capstone-build-day-i/project/index.html`](../../chapters/session-13-3-capstone-build-day-i/project/index.html).

## What's next

Session 13.4 — **Real-World Case Study Day II + Capstone Build Day II** — covers `meridian-health`'s stale-retrieval-index incident and takes corvus-desk through M3: observability, security, and cost attribution, applying today's IaC/GitOps foundation directly.
