# Session 8.4: ArgoCD / Flux in Practice

**Week:** 8 — Continuous Delivery & GitOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 8.3 made the case for GitOps in the abstract: desired state lives in Git, an agent pulls and reconciles instead of a pipeline pushing, and the cluster is continuously kept in sync with whatever Git says — not just synced once at deploy time. That's a set of principles, and principles alone don't tell you what to actually type into a repository on a Tuesday afternoon. This chapter is where that case turns into a tool. ArgoCD (with Flux as the widely-used alternative, covered briefly) is what most teams reach for to make GitOps concrete — not because it's the only option, but because its core abstraction, the **Application** resource, has become the default vocabulary for "here is what should be running, here is where it should come from, here is how aggressively to enforce it," the same way Terraform's `resource` block became the default vocabulary for infrastructure as code.

No real cluster is required for this chapter. Like Session 7.2's Terraform walkthrough, you're going to read real, complete configuration and understand exactly what each field does and why — the worked-example-through-config approach, not a live demo.

---

## Part 1: The Application Resource — ArgoCD's Core Abstraction

### A Kubernetes object that describes a deployment, declaratively

Everything ArgoCD does is built around one custom resource: the **Application**. It's a Kubernetes object — the same way a Deployment or a Service is a Kubernetes object — except instead of describing a running workload directly, it describes *where the desired state for a workload lives* and *where it should be applied*. Here's a real, complete example for a small service:

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">answer-svc-prod-application.yaml</span>
</div>
<pre><code>apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: answer-svc-prod
  namespace: argocd
spec:
  project: default

  source:
    repoURL: https://github.com/acme/answer-svc-deploy.git
    targetRevision: main
    path: environments/prod

  destination:
    server: https://kubernetes.default.svc
    namespace: answer-svc

  syncPolicy:
    automated:
      selfHeal: true
      prune: true
    syncOptions:
      - CreateNamespace=true</code></pre>
</div>

Read every field literally, because each one answers a specific question a deployment always has to answer somehow, and GitOps' whole argument is that the answer should be written down instead of living in someone's head or a runbook:

- **`spec.source`** answers "where does desired state actually live?" — a Git repository (`repoURL`), a specific ref to track (`targetRevision` — a branch, tag, or commit), and a `path` within that repo holding the manifests (plain YAML, a Helm chart, or a Kustomize overlay — ArgoCD understands all three). This is the single source of truth Session 8.3 argued for, made concrete: not "whatever's currently applied to the cluster," but this exact repo, this exact path.
- **`spec.destination`** answers "where should it be applied?" — which cluster (`server` — `https://kubernetes.default.svc` means "the same cluster ArgoCD itself runs in," but it can just as easily be a different cluster's API endpoint) and which namespace within it.
- **`spec.syncPolicy`** answers "how aggressively should ArgoCD enforce this?" — covered in full in Part 2, because this is the field that determines whether GitOps is a background safety net or an actively enforced guarantee.
- **`spec.project`** groups Applications for access control and policy (which repos, which destinations, which resource kinds an Application is even allowed to reference) — a real multi-team ArgoCD install uses this heavily; for a single-team setup, `default` is a reasonable starting point.

<div class="what-is">
<span class="label">What is... why is the Application resource itself a Kubernetes object?</span>
It sounds circular — a Kubernetes object that describes how to deploy things to Kubernetes — but it's the mechanism that makes ArgoCD's own operation GitOps-compatible. Because an Application is just a Custom Resource, it can itself be stored in Git and applied declaratively, which is exactly what Part 4's app-of-apps pattern relies on: a "parent" Application whose entire job is to declare a set of "child" Applications, all version-controlled the same way as everything else. There's no special, un-versioned ArgoCD configuration living outside the GitOps model — the tool eats its own dog food.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>An Application is a Kubernetes custom resource: it declares a Git repo + path (desired state), a cluster + namespace (destination), and a sync policy (enforcement).</li>
<li><code>spec.source</code> is the single source of truth Session 8.3 argued for — a specific repo, ref, and path, not "whatever's currently applied."</li>
<li>Because Application is itself a Kubernetes object, it can live in Git too — which is exactly what makes the app-of-apps pattern (Part 4) possible.</li>
</ul>
</div>

---

## Part 2: Sync Policies — Manual, Automated, selfHeal, and Prune

### Manual sync: a human reviews the diff, then clicks

With no `syncPolicy.automated` block at all, an Application defaults to **manual sync**: ArgoCD continuously compares the live cluster state against Git and shows the diff, but nothing gets applied until a human explicitly runs `argocd app sync answer-svc-prod` (or clicks Sync in the UI) after reviewing exactly what's about to change. This is the GitOps equivalent of Session 8.1's Continuous Delivery — the pipeline (ArgoCD, here) prepares everything and waits for an explicit release decision.

### Automated sync: reconciliation without waiting for a human

Adding `syncPolicy.automated` (as in Part 1's example) removes that gate: the moment ArgoCD detects Git has changed, it applies the new desired state automatically, no human approval step in between. This is the GitOps equivalent of Continuous Deployment — and it comes with two commonly-paired options that change what "automated" actually enforces:

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">sync-policy-options.txt</span>
</div>
<pre><code>syncPolicy:
  automated:
    selfHeal: true    # revert any out-of-band cluster change back to match Git,
                       # automatically, the moment ArgoCD's next reconcile loop runs
    prune: true        # delete any resource that's no longer declared in Git,
                       # not just apply the ones that are</code></pre>
</div>

**`selfHeal`** is Session 8.3's "continuously reconciled" principle made concrete and enforced. Without it, automated sync only reacts to *Git* changing — if someone runs `kubectl edit` against a live resource and manually changes something, ArgoCD's next reconcile loop notices the drift but does nothing about it beyond flagging the Application as `OutOfSync`. With `selfHeal: true`, that same manual edit gets silently and automatically reverted back to whatever Git says, typically within seconds to a few minutes, depending on the reconcile interval.

**`prune`** controls deletions specifically: if a resource that Git used to declare is removed from the manifests, `prune: true` means ArgoCD deletes the corresponding live resource on the next sync. Without it, removing something from Git only stops ArgoCD from *managing* it — the resource stays running in the cluster, orphaned, until someone notices and cleans it up by hand.

### The real trade-off: automated sync + selfHeal changes the incident-response playbook

`automated` + `selfHeal` is powerful — it's the closest thing to a guarantee that "what's running matches Git" ever actually holds, continuously, not just at deploy time. But it means a very specific, very common habit stops working: **a human can no longer "just quickly patch something in the cluster to fix an emergency" without the patch snapping back.** That's not a bug in the feature — self-healing is doing exactly what it's supposed to do — but it's a real behavior change that has to be understood *before* an incident, not discovered during one.

<div class="real-world">
<span class="label">The Secret That Kept Coming Back</span>
An on-call engineer gets paged: a service is failing to authenticate against a downstream API because of an expired credential. Under pressure, they do what years of pre-GitOps habit trained them to do — <code>kubectl edit secret api-credentials</code>, paste in a fresh token, save, watch the pods pick it up, confirm the alert clears. Twelve minutes later, the exact same alert fires again. The fresh token is gone, replaced by the old expired one. Nothing "broke" — ArgoCD's <code>selfHeal</code> did precisely what it was configured to do: it noticed the live Secret no longer matched what Git declared (the old, expired value, because nobody had touched the actual source-of-truth manifest) and reverted it. The manual patch was never going to survive contact with a reconcile loop that runs every few minutes by design. The fix that actually holds is the same edit, committed to the Git path this Application's <code>source</code> points at, so that the "true" desired state <em>is</em> the fix — at which point <code>selfHeal</code> stops being the enemy and goes back to being the thing that makes sure the fix, once merged, actually takes effect and stays in effect everywhere, automatically.
</div>

The practical consequence: under GitOps with `selfHeal` enabled, the incident-response playbook has to change — **fix Git, not the cluster, even during an outage.** That's a real cost during a live incident (a PR and a merge take longer than one `kubectl edit`), but it buys something the old playbook never had: the emergency fix is automatically reviewable, automatically the new source of truth, and automatically applied everywhere the same Application definition is used — not a one-off hand-edit someone has to remember to also make permanent later, and often doesn't.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Manual sync: ArgoCD shows the diff, a human explicitly triggers apply — GitOps' version of Continuous Delivery.</li>
<li>Automated sync: ArgoCD applies the moment Git changes, no human gate — GitOps' version of Continuous Deployment.</li>
<li><code>selfHeal</code> reverts out-of-band cluster changes back to match Git automatically; <code>prune</code> deletes resources no longer declared in Git.</li>
<li>The real trade-off: automated sync + selfHeal means "quickly patch the cluster to fix an emergency" no longer works — the incident-response playbook has to change to "fix Git, not the cluster," even mid-outage.</li>
</ul>
</div>

---

## Part 3: Health Checks and Sync Status — Two Different Signals

### "Applied without error" is not the same claim as "actually working"

ArgoCD tracks two independent signals for every Application, and conflating them is one of the most common ways a team misreads its own dashboard:

- **Sync status** (`Synced` / `OutOfSync`) answers: does the live cluster state match what Git declares? This is purely a diff comparison — it's `Synced` the moment every manifest has been successfully applied via the Kubernetes API, regardless of whether anything is actually working afterward.
- **Health status** (`Healthy` / `Progressing` / `Degraded` / `Missing` / `Unknown`) answers a completely different question: is the deployed thing actually functioning? For a standard Kubernetes Deployment, ArgoCD's built-in health check waits for the ReplicaSet to reach the desired replica count *and* for those pods to actually report Ready — not just "the API accepted the apply call."

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">sync-vs-health.txt</span>
</div>
<pre><code>$ argocd app get answer-svc-prod

Sync Status:   Synced      <-- manifests match Git, apply succeeded
Health Status: Degraded    <-- but the pods are crash-looping

These are TWO DIFFERENT SIGNALS. A dashboard that only shows one
of them is answering only half the question "is this deployment okay?"</code></pre>
</div>

`Synced` + `Degraded` is a completely normal, very informative combination: it means "the desired state was applied exactly as declared, and the desired state itself doesn't work" — a bad image tag, a missing environment variable, a config value that crashes the container on startup. `OutOfSync` + `Healthy` is also possible and just as informative: everything currently running is fine, but it no longer matches what Git says it should be (classic drift, or a change waiting on a manual sync). A real dashboard, and a real on-call runbook, has to treat these as two axes, not one — "green" only means something once you know which of the two signals it's describing.

<div class="what-is">
<span class="label">What is... a custom health check, and why would the default ever not be enough?</span>
ArgoCD ships built-in health checks for standard Kubernetes types (Deployment, StatefulSet, Ingress, and others) based on generic signals like replica readiness. For a custom resource — or for a workload where "the pod is Running" genuinely doesn't mean "this is working" — ArgoCD supports a custom health check written in Lua, evaluated against the live resource's status fields, returning one of the same Healthy/Progressing/Degraded states. Part 4 covers exactly why this matters more than it sounds like it should for AI-serving infrastructure specifically.
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Sync status and health status are independent signals — sync answers "does live state match Git," health answers "is it actually working."</li>
<li><code>Synced</code> + <code>Degraded</code> means the wrong thing got applied correctly; <code>OutOfSync</code> + <code>Healthy</code> means the right thing is running but doesn't match Git anymore.</li>
<li>Built-in health checks (readiness, replica count) are a generic proxy for "working" — not always an accurate one, which is exactly the gap a custom health check exists to close.</li>
</ul>
</div>

---

## Part 4: App-of-Apps, and Why Health and Promotion Mean More for AI Infrastructure

### App-of-apps: an Application that manages other Applications

A single team can hand-manage a handful of Application resources directly. A platform running dozens of services across multiple environments needs a way to declare *all* of them consistently — which is what the **app-of-apps pattern** does: one root Application whose `source.path` points at a directory containing nothing but other Application manifests. Applying the root Application causes ArgoCD to create every child Application it declares, each of which then syncs its own actual workload manifests independently. It's the same recursive idea as Terraform modules (Session 7.3) or a Kubernetes Deployment managing ReplicaSets managing Pods — one declarative layer managing the next one down, so that onboarding a new service means adding one file to a directory, not remembering a manual `kubectl apply` step nobody wrote down anywhere.

### Why "the pod is Running" isn't enough for a model-serving Application

Part 3's default health check — replica count and pod readiness — was designed for stateless web services, where "the process started and is accepting connections" is a genuinely reasonable proxy for "this is working." A model-serving Application breaks that assumption specifically: a container can start successfully, pass its liveness probe, and report `Running` while the actual model weights are still loading into memory, failed to load at all, or loaded onto the wrong device — none of which a generic Kubernetes readiness probe was ever built to detect. **"The pod is Running" and "the model actually loaded and is responding correctly" are different claims**, the exact same gap Session 8.1 described between "tests passed" and "this model is safe to serve." Closing it means a custom readiness probe (an endpoint the serving container exposes that actually attempts a small inference and reports failure if it can't) wired into ArgoCD as a custom health check — not the Kubernetes default, because the Kubernetes default structurally cannot see the difference between "healthy" and "quietly broken but technically running."

### Model promotion as a reviewable, auditable Git diff

Session 8.1 introduced dev → staging → prod as environments with different risk tolerance. Under GitOps, that promotion path is literally implemented as separate directories (or branches) per environment in the same Git repository — `environments/dev/`, `environments/staging/`, `environments/prod/`, each with its own Application pointing at its own path, exactly like Part 1's example pointed at `environments/prod`. **"Promoting" a model version from staging to prod is a pull request that changes one line** — an image tag, a checkpoint reference, a config value — in the prod directory, reviewed and merged like any other code change, rather than a manual deployment action someone has to remember to perform correctly and consistently every single time.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">promote-checkpoint.diff</span>
</div>
<pre><code>diff --git a/environments/prod/deployment.yaml b/environments/prod/deployment.yaml
--- a/environments/prod/deployment.yaml
+++ b/environments/prod/deployment.yaml
@@ -12,7 +12,7 @@ spec:
       containers:
         - name: model-server
-          image: registry.acme.com/answer-model:checkpoint-2026-07-14
+          image: registry.acme.com/answer-model:checkpoint-2026-07-29
           resources:
             limits:
               nvidia.com/gpu: "1"</code></pre>
</div>

That's the entire promotion action — one reviewable line, in a pull request, with a diff a reviewer can actually read and a Git history that permanently records who approved promoting exactly this checkpoint and when. Whether that PR needs a human sign-off before merge, an automated eval-score gate, or both is a policy decision — the same kind of policy decision Session 8.1's promotion-gate project asked you to design — but the mechanism carrying it out is just Git, doing exactly what Git already does for code.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>App-of-apps: one root Application declares a set of child Applications, so onboarding a new service means adding a file to Git, not a manual step.</li>
<li>A model-serving Application's default health check ("pod is Running") can't see the difference between "model loaded and responding" and "quietly broken but technically running" — closing that gap needs a custom readiness probe wired in as a custom health check.</li>
<li>Model promotion across dev/staging/prod is implemented as separate directories or branches in the same repo — "promoting" is a one-line, reviewable pull request, not a manual action anyone has to remember to perform correctly.</li>
</ul>
</div>

<details>
<summary>Go Deeper: what does Flux do differently from ArgoCD?</summary>
<p>
Flux is built around the same core GitOps principles as ArgoCD — Git as source of truth, an in-cluster agent that pulls and reconciles — but it's structured as a set of composable Kubernetes controllers (source-controller watches Git/Helm/OCI repositories, kustomize-controller and helm-controller apply the manifests, image-automation-controller can even open a PR automatically when a new container image is published) rather than one unified Application resource with a UI and CLI built in. The practical difference shows up mostly in ergonomics and integration style: ArgoCD tends to be reached for when a visual dashboard and a single, unified resource type matter to the team; Flux tends to be reached for when a team wants GitOps to compose tightly with an existing Kubernetes-controller-based toolchain, or wants automated image updates (a new image tag opening its own PR) as a first-class built-in feature rather than a separately bolted-on pipeline step. Both fully implement Session 8.3's principles; this chapter's `selfHeal`/`prune`/health-check concepts all have direct Flux equivalents (`prune` is Flux's default behavior on a `Kustomization`, for instance) — the underlying trade-offs described here aren't ArgoCD-specific.
</p>
</details>

---

## Points to Remember

- **The Application resource declares three things**: where desired state lives (`source` — repo, ref, path), where it should be applied (`destination` — cluster, namespace), and how aggressively to enforce it (`syncPolicy`).
- **Manual sync waits for a human to review the diff and trigger apply; automated sync reconciles the moment Git changes** — the same Delivery-vs-Deployment trade-off Session 8.1 introduced, now expressed as a sync policy field.
- **`selfHeal` reverts out-of-band cluster changes back to match Git automatically; `prune` deletes resources no longer declared in Git** — both are commonly paired with automated sync to make "continuously reconciled" an enforced guarantee, not just a background suggestion.
- **Automated sync + selfHeal changes the incident-response playbook**: a manual `kubectl edit` fix no longer survives the next reconcile loop — the fix has to go into Git, even mid-incident, or it gets silently reverted.
- **Sync status and health status are two different, independent signals** — `Synced` means the live state matches Git; `Healthy` means what's running is actually working. A real dashboard needs both, not just one.
- **The app-of-apps pattern lets one root Application declare a whole set of child Applications**, so onboarding a new service is a Git commit, not a manual step nobody wrote down.
- **A model-serving Application needs a custom health check, not the Kubernetes default** — "the pod is Running" can't distinguish "the model loaded and is responding correctly" from "quietly broken but technically alive."
- **Model promotion across dev/staging/prod is a one-line, reviewable pull request** — a directory-per-environment (or branch-per-environment) layout in the same Git repo, not a manual deployment action someone has to remember to perform correctly every time.

---

## Quick Check: Fill in the Blanks

1. An ArgoCD Application's `spec.__________` declares the Git repo, ref, and path holding the desired manifests.
2. With `syncPolicy.automated.__________` set to true, ArgoCD automatically reverts any out-of-band cluster change back to match Git.
3. `syncPolicy.automated.__________` set to true means ArgoCD deletes resources that are no longer declared in Git.
4. `Synced` describes whether live state matches Git; `__________` describes whether what's running is actually working.
5. Under GitOps with selfHeal enabled, the incident-response playbook has to change to "fix __________, not the cluster," even mid-outage.
6. The __________ pattern lets one root Application declare a whole set of child Applications.

**Answers:** 1. source — 2. selfHeal — 3. prune — 4. Health status (Healthy/Degraded/etc.) — 5. Git — 6. app-of-apps

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-08/session-8.4-quiz.md`](../../assessments/quizzes/week-08/session-8.4-quiz.md) · Answer key: [`assessments/answer-keys/week-08/session-8.4-quiz-answers.md`](../../assessments/answer-keys/week-08/session-8.4-quiz-answers.md)

Interview-style questions for this topic:

1. *"Walk me through the fields of an ArgoCD Application manifest — what does each one actually control?"*
2. *"Explain `selfHeal` and `prune`, and describe a real scenario where `selfHeal` surprises a team that isn't expecting it."*
3. *"What's the difference between an Application's sync status and its health status? Give an example where they'd disagree."*
4. *"Why does a model-serving Application need a custom health check instead of relying on Kubernetes' default readiness signal?"*
5. *"How would you implement a dev → staging → prod promotion pipeline for a model checkpoint using GitOps, and what makes that promotion auditable in a way a manual deploy isn't?"*

---

## Core path — guided activity

**Build an ArgoCD sync-policy validator.** You'll write a small Python script that takes a list of Application manifests (`applications.json` — each with fields like `automated_sync`, `self_heal`, `prune`, `target_environment`, `health_check_configured`) and flags risky configurations against a small set of policy rules — a prod Application running automated sync without selfHeal, an automated-sync Application with no health check configured, and prune enabled without automated sync — printing a clear risk report for each Application. Full instructions: [`codebase/exercises/week-08/session-8.4/`](../../codebase/exercises/week-08/session-8.4/).

## Pro path — extended challenge

Design the **ArgoCD Application and sync-policy setup for a model-serving platform across dev, staging, and prod** — deciding where automated sync + selfHeal is safe versus dangerous, and specifically how a model-version promotion pull request should be reviewed differently from an ordinary application-code promotion. Full instructions: [`chapters/session-8-4-argocd-flux-in-practice/project/index.html`](../../chapters/session-8-4-argocd-flux-in-practice/project/index.html).

## What's next

Session 8.5 — **Progressive Delivery for Models** — takes this session's GitOps-managed deployment and asks the next question: once the desired state in Git can change automatically, how do you roll out a *new model version specifically* — canary traffic splitting and shadow testing — so a regression is caught against a small slice of traffic before it's serving everyone.
