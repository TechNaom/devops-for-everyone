/*
  Single source of truth for the course's session roster, used by
  assets/sidebar.js to render the persistent left-hand navigation, and by
  docs/curriculum/index.html conceptually (kept in sync by hand there).

  `path` is the file path from the repo root to that session's lesson.html.
  Leave `path: null` for sessions that haven't been built yet in the new
  template — the sidebar renders those as plain, non-clickable
  "coming soon" text.

  `subtopics`, when present, is the list of that session's lesson.html
  sub-sections — `{ id, title }`, where `id` matches the anchor id on that
  section's <h2> (or its wrapping <div class="subtopic">) in lesson.html.
  The sidebar renders these nested under the session link as `#id` anchors.
  Leave it off (or empty) for sessions without a `path` yet.
*/

window.GFE_MODULES = [
  {
    title: "Week 1 — Foundations & DevOps Culture",
    examPath: "assessments/written-exams/week-01-exam.md",
    chapters: [
      { id: "session-1-1", num: "1.1", title: "What DevOps Actually Is (and Isn't)", path: "chapters/session-1-1-what-devops-actually-is-and-isnt/lesson.html", subtopics: [
        { id: "wall-of-confusion", title: "The Wall of Confusion" },
        { id: "the-three-ways", title: "The Three Ways" },
        { id: "myths-vs-reality", title: "Myths vs. Reality" },
        { id: "where-ai-changes-the-picture", title: "Where the AI Era Changes the Picture" }
      ] },
      { id: "session-1-2", num: "1.2", title: "The Software Delivery Lifecycle, End to End", path: "chapters/session-1-2-the-software-delivery-lifecycle-end-to-end/lesson.html", subtopics: [
        { id: "lifecycle-as-a-loop", title: "The Lifecycle as a Loop" },
        { id: "where-devops-intervenes", title: "Where DevOps Practice Intervenes" },
        { id: "a-change-traced-end-to-end", title: "A Change, Traced End to End" },
        { id: "measuring-the-loop", title: "Measuring the Loop: DORA Metrics" }
      ] },
      { id: "session-1-3", num: "1.3", title: "Version Control at Scale", path: "chapters/session-1-3-version-control-at-scale/lesson.html", subtopics: [
        { id: "org-decision", title: "Version Control Strategy Is an Organizational Decision" },
        { id: "gitflow", title: "GitFlow: The Long-Lived-Branch Model" },
        { id: "trunk-based", title: "Trunk-Based Development" },
        { id: "worked-comparison", title: "A Worked Comparison" },
        { id: "monorepo-polyrepo", title: "Monorepo vs. Polyrepo" }
      ] },
      { id: "session-1-4", num: "1.4", title: "The ML/AI Lifecycle vs. the Software Lifecycle", path: "chapters/session-1-4-the-ml-ai-lifecycle-vs-the-software-lifecycle/lesson.html", subtopics: [
        { id: "two-shapes", title: "Two Different Shapes of Lifecycle" },
        { id: "non-determinism", title: "Non-Determinism Breaks Traditional Testing" },
        { id: "data-dependency", title: "Data as a First-Class Dependency" },
        { id: "drift", title: "Drift: Behavior Changes Without a Deploy" }
      ] },
      { id: "session-1-5", num: "1.5", title: "Blameless Postmortems & the DevOps Culture Shift", path: "chapters/session-1-5-blameless-postmortems-and-the-devops-culture-shift/lesson.html", subtopics: [
        { id: "blameless-mechanism", title: "Why \"Blameless\" Is a Mechanism, Not Manners" },
        { id: "psychological-safety", title: "Psychological Safety, Defined Precisely" },
        { id: "postmortem-template", title: "The Postmortem Template" },
        { id: "worked-postmortem", title: "A Worked Postmortem" }
      ] },
      { id: "session-1-6", num: "1.6", title: "Week 1 Lab — Mini Build Day", path: "chapters/session-1-6-week-1-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 2 — Linux, Networking & Scripting for DevOps",
    examPath: "assessments/written-exams/week-02-exam.md",
    chapters: [
      { id: "session-2-1", num: "2.1", title: "The Linux Toolbox Every DevOps Engineer Actually Uses", path: "chapters/session-2-1-the-linux-toolbox-every-devops-engineer-actually-uses/lesson.html", subtopics: [
        { id: "processes", title: "Processes" },
        { id: "systemd", title: "systemd" },
        { id: "file-permissions", title: "File Permissions" },
        { id: "package-management", title: "Package Management" }
      ] },
      { id: "session-2-2", num: "2.2", title: "Networking Fundamentals", path: "chapters/session-2-2-networking-fundamentals/lesson.html", subtopics: [
        { id: "tcp-ip-fundamentals", title: "TCP/IP Fundamentals from an Ops Lens" },
        { id: "dns-resolution", title: "DNS — How Resolution Actually Works" },
        { id: "load-balancers", title: "Load Balancers — Distribution, Health Checks, and Zero-Downtime Deploys" },
        { id: "worked-scenario", title: "A Worked Scenario — \"It's Up, But Nobody Can Reach It\"" }
      ] },
      { id: "session-2-3", num: "2.3", title: "Shell Scripting for Automation", path: "chapters/session-2-3-shell-scripting-for-automation/lesson.html", subtopics: [
        { id: "why-discipline-matters", title: "Why Discipline Matters More in Unattended Automation" },
        { id: "set-euo-pipefail", title: "set -euo pipefail, Flag by Flag" },
        { id: "quoting-discipline", title: "Quoting Discipline" },
        { id: "idempotency-and-cleanup", title: "Idempotency, Cleanup & Meaningful Exit Codes" }
      ] },
      { id: "session-2-4", num: "2.4", title: "Python for Ops", path: "chapters/session-2-4-python-for-ops/lesson.html", subtopics: [
        { id: "why-python-earns-a-seat", title: "Why Python Earns a Seat Next to Bash" },
        { id: "building-a-cli-with-argparse", title: "Building a Real CLI with argparse" },
        { id: "error-handling-and-exit-codes", title: "Error Handling That Doesn't Page You a Stack Trace" },
        { id: "subprocess-safely", title: "subprocess: Calling Out to Shell Commands Safely" }
      ] },
      { id: "session-2-5", num: "2.5", title: "GPU & CUDA Environment Basics", path: "chapters/session-2-5-gpu-and-cuda-environment-basics/lesson.html", subtopics: [
        { id: "gpu-mental-model", title: "A GPU Is Not Just a Faster CPU" },
        { id: "nvidia-smi", title: "nvidia-smi: Reading the One Tool That Tells You the Truth" },
        { id: "version-alignment", title: "The Version-Alignment Problem, and the Silent Fallback" },
        { id: "containers-gpu", title: "Containers Add a Layer" }
      ] },
      { id: "session-2-6", num: "2.6", title: "Week 2 Lab — Mini Build Day", path: "chapters/session-2-6-week-2-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 3 — Continuous Integration",
    examPath: "assessments/written-exams/week-03-exam.md",
    chapters: [
      { id: "session-3-1", num: "3.1", title: "What CI Actually Buys You", path: "chapters/session-3-1-what-ci-actually-buys-you/lesson.html", subtopics: [
        { id: "ci-practice-not-tool", title: "CI Is a Practice, Not a Server" },
        { id: "testing-pyramid", title: "The Testing Pyramid" },
        { id: "fast-feedback", title: "Fast Feedback Is the Actual Product" },
        { id: "fail-fast-design", title: "Fail-Fast Design" }
      ] },
      { id: "session-3-2", num: "3.2", title: "Designing a Build Pipeline", path: "chapters/session-3-2-designing-a-build-pipeline/lesson.html", subtopics: [
        { id: "anatomy-of-a-pipeline", title: "The Anatomy of a Build Pipeline" },
        { id: "caching", title: "Caching: What Gets Cached, and Why Invalidation Is Hard" },
        { id: "artifact-management", title: "Artifact Management: Build Once, Deploy Many Times" },
        { id: "worked-example", title: "A Worked Example: invoicing-api" }
      ] },
      { id: "session-3-3", num: "3.3", title: "Testing Automation in CI", path: "chapters/session-3-3-testing-automation-in-ci/lesson.html", subtopics: [
        { id: "unit-integration-in-ci", title: "Unit and Integration Tests in CI Practice" },
        { id: "contract-testing", title: "Contract Testing" },
        { id: "flaky-test-problem", title: "The Flaky Test Problem" },
        { id: "worked-example", title: "A Worked Example: Diagnosing and Fixing Real Flakiness" },
        { id: "flaky-debt-at-scale", title: "Managing Flaky-Test Debt at Architect Scale" }
      ] },
      { id: "session-3-4", num: "3.4", title: "CI for Machine Learning", path: "chapters/session-3-4-ci-for-machine-learning/lesson.html", subtopics: [
        { id: "data-versioning", title: "Data Versioning: Training Data as a Tracked Artifact" },
        { id: "validation-gates", title: "Model Validation Gates" },
        { id: "reproducible-runs", title: "Reproducible Training Runs" },
        { id: "ci-pipeline", title: "Putting It Together: A CI Pipeline for a Small ML Component" }
      ] },
      { id: "session-3-5", num: "3.5", title: "Pipeline-as-Code", path: "chapters/session-3-5-pipeline-as-code/lesson.html", subtopics: [
        { id: "pipeline-as-code", title: "Why the Pipeline Belongs in Code" },
        { id: "actions-internals", title: "Actions Internals: Workflows, Jobs, Steps, Runners" },
        { id: "reusable-workflows", title: "Reusable Workflows: One Pipeline, Many Repos" },
        { id: "composite-vs-reusable", title: "Composite Actions vs. Reusable Workflows" }
      ] },
      { id: "session-3-6", num: "3.6", title: "Week 3 Lab — Mini Build Day", path: "chapters/session-3-6-week-3-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 4 — Containers Deep Dive",
    examPath: "assessments/written-exams/week-04-exam.md",
    chapters: [
      { id: "session-4-1", num: "4.1", title: "Why Containers, Really", path: "chapters/session-4-1-why-containers-really/lesson.html", subtopics: [
        { id: "works-on-my-machine", title: "\"Works on My Machine\"" },
        { id: "namespaces-cgroups", title: "Namespaces and Cgroups" },
        { id: "containers-vs-vms", title: "Containers vs. VMs" },
        { id: "images-vs-containers", title: "Images vs. Containers" }
      ] },
      { id: "session-4-2", num: "4.2", title: "Writing Production-Grade Dockerfiles", path: "chapters/session-4-2-writing-production-grade-dockerfiles/lesson.html", subtopics: [
        { id: "dockerfile-fundamentals", title: "Dockerfile Fundamentals Done Right" },
        { id: "multi-stage-builds", title: "Multi-Stage Builds" },
        { id: "image-size-discipline", title: "Image-Size Discipline" },
        { id: "worked-example", title: "A Worked Before/After Example" }
      ] },
      { id: "session-4-3", num: "4.3", title: "Container Security", path: "chapters/session-4-3-container-security/lesson.html", subtopics: [
        { id: "different-problem", title: "Why This Is a Different Problem" },
        { id: "non-root", title: "Running as Non-Root" },
        { id: "minimal-base-images", title: "Minimal Base Images" },
        { id: "image-scanning", title: "Image Scanning as a CI Gate" },
        { id: "supply-chain", title: "Supply-Chain Basics" }
      ] },
      { id: "session-4-4", num: "4.4", title: "Packaging Large Model Artifacts", path: "chapters/session-4-4-packaging-large-model-artifacts/lesson.html", subtopics: [
        { id: "why-it-breaks", title: "Why Model Artifacts Break the Normal Container Story" },
        { id: "core-pattern", title: "The Core Pattern: Separate the Weights from the Image" },
        { id: "layer-discipline", title: "When Weights Must Ship In the Image" },
        { id: "startup-download", title: "The Startup-Time Download Pattern, Correctly" }
      ] },
      { id: "session-4-5", num: "4.5", title: "Container Registries", path: "chapters/session-4-5-container-registries/lesson.html", subtopics: [
        { id: "what-is-a-registry", title: "What a Registry Actually Is" },
        { id: "tagging-strategy", title: "Image Tagging Strategy" },
        { id: "promotion-pipelines", title: "Image Promotion Pipelines" },
        { id: "retention-policies", title: "Retention Policies" }
      ] },
      { id: "session-4-6", num: "4.6", title: "Week 4 Lab — Mini Build Day", path: "chapters/session-4-6-week-4-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 5 — Kubernetes Fundamentals",
    examPath: "assessments/written-exams/week-05-exam.md",
    chapters: [
      { id: "session-5-1", num: "5.1", title: "Kubernetes' Actual Job", path: "chapters/session-5-1-kubernetes-actual-job/lesson.html", subtopics: [
        { id: "the-problem", title: "The Problem Kubernetes Actually Solves" },
        { id: "control-loop", title: "The Control-Loop / Desired-State Model" },
        { id: "control-plane", title: "The Control Plane and Worker Nodes" },
        { id: "same-mechanism", title: "Why It's All the Same Mechanism" }
      ] },
      { id: "session-5-2", num: "5.2", title: "Pods, Deployments & Services", path: "chapters/session-5-2-pods-deployments-and-services/lesson.html", subtopics: [
        { id: "pods", title: "Pods" },
        { id: "deployments", title: "Deployments" },
        { id: "services", title: "Services & Label Selectors" },
        { id: "service-types", title: "ClusterIP, NodePort & LoadBalancer" }
      ] },
      { id: "session-5-3", num: "5.3", title: "ConfigMaps, Secrets & Configuration Management", path: "chapters/session-5-3-configmaps-secrets-and-configuration-management/lesson.html", subtopics: [
        { id: "why-not-baked-in", title: "Why Configuration Doesn't Belong in the Image" },
        { id: "configmaps", title: "ConfigMaps" },
        { id: "secrets", title: "Secrets: What They Are, and What They Are NOT" },
        { id: "worked-example", title: "A Worked Example" }
      ] },
      { id: "session-5-4", num: "5.4", title: "Scheduling AI Workloads", path: "chapters/session-5-4-scheduling-ai-workloads/lesson.html", subtopics: [
        { id: "requests-limits", title: "Requests and Limits" },
        { id: "qos-classes", title: "Quality of Service (QoS) Classes" },
        { id: "gpu-scheduling", title: "GPU Resource Scheduling" },
        { id: "worked-example", title: "Worked Example: Scheduling a GPU Training Pod" }
      ] },
      { id: "session-5-5", num: "5.5", title: "Debugging a Broken Deployment", path: "chapters/session-5-5-debugging-a-broken-deployment/lesson.html", subtopics: [
        { id: "diagnostic-toolkit", title: "The Diagnostic Toolkit" },
        { id: "failure-modes", title: "Common Failure Modes" },
        { id: "methodology", title: "A Systematic Methodology" }
      ] },
      { id: "session-5-6", num: "5.6", title: "Week 5 Lab — Mini Build Day", path: "chapters/session-5-6-week-5-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 6 — Kubernetes at Production Scale",
    examPath: "assessments/written-exams/week-06-exam.md",
    chapters: [
      { id: "session-6-1", num: "6.1", title: "Cluster Networking & the CNI", path: "chapters/session-6-1-cluster-networking-and-the-cni/lesson.html", subtopics: [
        { id: "flat-network", title: "The Flat Network Model Kubernetes Assumes" },
        { id: "cni-job", title: "What a CNI Plugin Actually Does" },
        { id: "cni-choice", title: "Choosing a CNI at Scale" },
        { id: "networkpolicy-dns", title: "NetworkPolicy and DNS" }
      ] },
      { id: "session-6-2", num: "6.2", title: "Storage in Kubernetes", path: "chapters/session-6-2-storage-in-kubernetes/lesson.html", subtopics: [
        { id: "ephemeral-pods", title: "Why Pods Are Ephemeral, and Why Storage Can't Be" },
        { id: "pv-pvc", title: "PersistentVolume and PersistentVolumeClaim" },
        { id: "storageclass", title: "StorageClass and Dynamic Provisioning" },
        { id: "access-modes", title: "Access Modes & StatefulSets vs Deployments" },
        { id: "worked-example", title: "Worked Example" }
      ] },
      { id: "session-6-3", num: "6.3", title: "Autoscaling", path: "chapters/session-6-3-autoscaling/lesson.html", subtopics: [
        { id: "hpa", title: "The Horizontal Pod Autoscaler (HPA)" },
        { id: "vpa", title: "The Vertical Pod Autoscaler (VPA)" },
        { id: "cluster-autoscaler", title: "The Cluster Autoscaler" },
        { id: "inference-autoscaling", title: "Autoscaling Inference Workloads" }
      ] },
      { id: "session-6-4", num: "6.4", title: "Model Serving Patterns", path: "chapters/session-6-4-model-serving-patterns/lesson.html", subtopics: [
        { id: "not-just-a-deployment", title: "Why Serving a Model Is Not \"Just a Deployment\"" },
        { id: "dynamic-batching", title: "Dynamic Batching, Concretely" },
        { id: "serving-platforms", title: "KServe, Triton & Seldon Core" },
        { id: "versioned-rollout", title: "Versioned Rollout: Canary & Shadow Traffic" }
      ] },
      { id: "session-6-5", num: "6.5", title: "Multi-Tenancy on Shared GPU Clusters", path: "chapters/session-6-5-multi-tenancy-on-shared-gpu-clusters/lesson.html", subtopics: [
        { id: "namespaces", title: "Namespaces" },
        { id: "resourcequota", title: "ResourceQuota" },
        { id: "limitrange", title: "LimitRange" },
        { id: "priority-preemption", title: "PriorityClasses and Preemption" },
        { id: "worked-example", title: "Worked Example: Two Teams, One 8-GPU Node Pool" }
      ] },
      { id: "session-6-6", num: "6.6", title: "Week 6 Lab — Mini Build Day", path: "chapters/session-6-6-week-6-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 7 — Infrastructure as Code",
    examPath: "assessments/written-exams/week-07-exam.md",
    chapters: [
      { id: "session-7-1", num: "7.1", title: "Why Infrastructure as Code", path: "chapters/session-7-1-why-infrastructure-as-code/lesson.html", subtopics: [
        { id: "click-ops-drift", title: "Click-Ops, Configuration Drift, and \"It Works on My Cloud Console\"" },
        { id: "iac-buys-you", title: "What Infrastructure as Code Actually Buys You" },
        { id: "declarative-vs-imperative", title: "Declarative vs. Imperative IaC" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-7-2", num: "7.2", title: "Terraform Fundamentals", path: "chapters/session-7-2-terraform-fundamentals/lesson.html", subtopics: [
        { id: "providers-resources", title: "Providers and Resources — The Two Building Blocks" },
        { id: "core-workflow", title: "The Core Workflow: init, plan, apply, destroy" },
        { id: "state-file", title: "The State File" },
        { id: "data-vs-resource", title: "Data Sources vs. Resources" },
        { id: "variables-outputs", title: "Variables, Outputs & a Worked GPU Example" }
      ] },
      { id: "session-7-3", num: "7.3", title: "Modules & Reusable Infrastructure", path: "chapters/session-7-3-modules-and-reusable-infrastructure/lesson.html", subtopics: [
        { id: "what-is-a-module", title: "What a Terraform Module Actually Is" },
        { id: "designing-interfaces", title: "Designing Good Module Interfaces" },
        { id: "versioning", title: "Versioning Modules" },
        { id: "gpu-node-pool", title: "The gpu-node-pool Module & the Leaky Abstraction Cost" }
      ] },
      { id: "session-7-4", num: "7.4", title: "State Management at Scale", path: "chapters/session-7-4-state-management-at-scale/lesson.html", subtopics: [
        { id: "local-state-fails-teams", title: "Why Local State Doesn't Work for a Team" },
        { id: "remote-state-and-locking", title: "Remote State Backends & State Locking" },
        { id: "multi-environment-strategy", title: "Multi-Environment State Strategy" },
        { id: "sensitivity-and-blast-radius", title: "State Sensitivity & a Shared GPU-Infra Blast Radius" }
      ] },
      { id: "session-7-5", num: "7.5", title: "Provisioning GPU Clusters & Cost-Aware IaC", path: "chapters/session-7-5-provisioning-gpu-clusters-and-cost-aware-iac/lesson.html", subtopics: [
        { id: "quota-bottleneck", title: "The GPU Quota Request Bottleneck" },
        { id: "spot-instances", title: "Spot/Preemptible GPU Instances" },
        { id: "capacity-type", title: "On-Demand vs. Reserved vs. Spot" },
        { id: "cost-tagging", title: "Mandatory Cost-Attribution Tagging" },
        { id: "worked-example", title: "Worked Example: A GPU Node Pool Module" }
      ] },
      { id: "session-7-6", num: "7.6", title: "Week 7 Lab — Mini Build Day", path: "chapters/session-7-6-week-7-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 8 — Continuous Delivery & GitOps",
    examPath: "assessments/written-exams/week-08-exam.md",
    chapters: [
      { id: "session-8-1", num: "8.1", title: "CD vs. CI", path: "chapters/session-8-1-cd-vs-ci/lesson.html", subtopics: [
        { id: "ci-job-ends", title: "Where CI's Job Actually Ends" },
        { id: "delivery-vs-deployment", title: "Continuous Delivery vs. Continuous Deployment" },
        { id: "blurring-the-line", title: "Why Teams Blur the Line (and What It Costs Them)" },
        { id: "why-matters-ai", title: "Why This Distinction Matters More for AI/ML Delivery" }
      ] },
      { id: "session-8-2", num: "8.2", title: "Deployment Strategies", path: "chapters/session-8-2-deployment-strategies/lesson.html", subtopics: [
        { id: "rolling", title: "Rolling — Replace in Place, Gradually" },
        { id: "blue-green", title: "Blue-Green — Two Full Environments, One Instant Switch" },
        { id: "canary", title: "Canary — Small Slice, Watch, Then Decide" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-8-3", num: "8.3", title: "GitOps Principles", path: "chapters/session-8-3-gitops-principles/lesson.html", subtopics: [
        { id: "what-is-gitops", title: "What GitOps Actually Is" },
        { id: "push-vs-pull", title: "Push-Based vs. Pull-Based Deployment" },
        { id: "four-principles", title: "The Four GitOps Principles" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-8-4", num: "8.4", title: "ArgoCD / Flux in Practice", path: "chapters/session-8-4-argocd-flux-in-practice/lesson.html", subtopics: [
        { id: "application-resource", title: "The Application Resource — ArgoCD's Core Abstraction" },
        { id: "sync-policies", title: "Sync Policies — Manual, Automated, selfHeal, and Prune" },
        { id: "health-vs-sync", title: "Health Checks and Sync Status — Two Different Signals" },
        { id: "app-of-apps-ai", title: "App-of-Apps, and Why Health and Promotion Mean More for AI Infrastructure" }
      ] },
      { id: "session-8-5", num: "8.5", title: "Progressive Delivery for Models", path: "chapters/session-8-5-progressive-delivery-for-models/lesson.html", subtopics: [
        { id: "shadow-testing", title: "Shadow Testing — Real Traffic, Zero Risk, and What That Costs You" },
        { id: "canary-eval-gates", title: "Canary Rollout with Evaluation Gates — Real Risk, Real Outcomes" },
        { id: "rollback-triggers", title: "Automated Rollback Triggers — Why \"5xx Spiked\" Isn't Enough" },
        { id: "gitops-convergence", title: "Why This Converges Everything from the Week" }
      ] },
      { id: "session-8-6", num: "8.6", title: "Week 8 Lab — Mini Build Day", path: "chapters/session-8-6-week-8-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Actually Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 9 — Cloud & AI Platform Engineering",
    examPath: "assessments/written-exams/week-09-exam.md",
    chapters: [
      { id: "session-9-1", num: "9.1", title: "Cloud Architecture Fundamentals", path: "chapters/session-9-1-cloud-architecture-fundamentals/lesson.html", subtopics: [
        { id: "compute", title: "Compute — Three Ways to Pay for Something to Run" },
        { id: "network", title: "Network — Controlling What Can Reach What" },
        { id: "storage", title: "Storage — Different Trade-offs for Different Access Patterns" },
        { id: "iam", title: "IAM — The Substrate Everything Else Sits On" }
      ] },
      { id: "session-9-2", num: "9.2", title: "Landing Zones & Account Structure", path: "chapters/session-9-2-landing-zones-and-account-structure/lesson.html", subtopics: [
        { id: "what-is-a-landing-zone", title: "What a Landing Zone Actually Is" },
        { id: "why-not-one-account", title: "Why Not One Giant Shared Account" },
        { id: "multi-account-patterns", title: "Multi-Account Patterns" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-9-3", num: "9.3", title: "Platform Engineering", path: "chapters/session-9-3-platform-engineering/lesson.html", subtopics: [
        { id: "cognitive-load", title: "The Cognitive Load Argument" },
        { id: "platform-as-product", title: "Platform as a Product, Not Just an Abstraction" },
        { id: "golden-path-vs-mandate", title: "Golden Path vs. Mandate" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-9-4", num: "9.4", title: "Building Blocks of an AI Platform", path: "chapters/session-9-4-building-blocks-of-an-ai-platform/lesson.html", subtopics: [
        { id: "model-registry", title: "Model Registry — More Than a Container Registry for Weights" },
        { id: "feature-store", title: "Feature Store — Solving Training/Serving Skew by Construction" },
        { id: "vector-db", title: "Vector-DB Infrastructure — the Same Skew Problem, for Retrieval" },
        { id: "paved-road-concrete", title: "The Paved Road, Made Concrete" }
      ] },
      { id: "session-9-5", num: "9.5", title: "The LLM Gateway / Routing Layer", path: "chapters/session-9-5-the-llm-gateway-routing-layer/lesson.html", subtopics: [
        { id: "what-and-why", title: "What an LLM Gateway Is, and Why Centralize It" },
        { id: "routing", title: "Routing — Picking the Right Model, Live" },
        { id: "caching", title: "Caching — Cutting Cost and Latency on Repeated Prompts" },
        { id: "rate-limiting", title: "Rate-Limiting, Quota Enforcement, and Why Centralizing Them Matters" }
      ] },
      { id: "session-9-6", num: "9.6", title: "Week 9 Lab — Mini Build Day", path: "chapters/session-9-6-week-9-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Actually Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 10 — Observability & SRE for AI Systems",
    examPath: "assessments/written-exams/week-10-exam.md",
    chapters: [
      { id: "session-10-1", num: "10.1", title: "The Three Pillars", path: "chapters/session-10-1-the-three-pillars/lesson.html", subtopics: [
        { id: "metrics", title: "Metrics — the Shape of the System, Cheaply" },
        { id: "logs", title: "Logs — the Detail of One Specific Event" },
        { id: "traces", title: "Traces — the Journey Across Services" },
        { id: "why-all-three", title: "Why You Need All Three Together (and Why This Matters More for AI)" }
      ] },
      { id: "session-10-2", num: "10.2", title: "Instrumenting a Service", path: "chapters/session-10-2-instrumenting-a-service/lesson.html", subtopics: [
        { id: "structured-logging", title: "Structured Logging vs. Unstructured Logging" },
        { id: "golden-signals", title: "The Four Golden Signals" },
        { id: "what-to-instrument", title: "What to Actually Instrument — and the Cost of Instrumenting It" },
        { id: "ai-infrastructure", title: "Why This Matters More for AI Infrastructure" }
      ] },
      { id: "session-10-3", num: "10.3", title: "SLOs, SLAs & Error Budgets", path: "chapters/session-10-3-slos-slas-and-error-budgets/lesson.html", subtopics: [
        { id: "sli-slo-sla", title: "SLI, SLO, SLA — In the Order They're Actually Derived" },
        { id: "error-budget-math", title: "Error Budgets — The Actual Math" },
        { id: "conversations", title: "The Actual Conversations Error Budgets Enable" },
        { id: "why-matters-ai", title: "Why This Matters More for AI Systems" }
      ] },
      { id: "session-10-4", num: "10.4", title: "Observability for AI Systems", path: "chapters/session-10-4-observability-for-ai-systems/lesson.html", subtopics: [
        { id: "token-cost-tracking", title: "Token-Cost Tracking as a First-Class Signal" },
        { id: "per-model-latency", title: "Latency Percentiles Per Model, Not Per Service" },
        { id: "drift-monitoring", title: "Drift Monitoring in Production — Skew, Continuously" },
        { id: "hallucination-monitoring", title: "Hallucination and Quality Monitoring — Proxies and Their Failure Modes" }
      ] },
      { id: "session-10-5", num: "10.5", title: "Incident Response & Chaos Engineering", path: "chapters/session-10-5-incident-response-and-chaos-engineering/lesson.html", subtopics: [
        { id: "not-improvisation", title: "Incident Response Is a Process, Not Improvisation" },
        { id: "on-call-discipline", title: "On-Call Discipline" },
        { id: "chaos-engineering", title: "Chaos Engineering — Controlled Failure, Not Chaos for Its Own Sake" },
        { id: "game-days", title: "Game Days — Practicing the Whole Process, Not Just the System" }
      ] },
      { id: "session-10-6", num: "10.6", title: "Week 10 Lab — Mini Build Day", path: "chapters/session-10-6-week-10-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Actually Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 11 — Security, Compliance, Cost & FinOps for AI",
    examPath: "assessments/written-exams/week-11-exam.md",
    chapters: [
      { id: "session-11-1", num: "11.1", title: "DevSecOps Fundamentals", path: "chapters/session-11-1-devsecops-fundamentals/lesson.html", subtopics: [
        { id: "what-is-devsecops", title: "What DevSecOps Actually Means, Beyond the Buzzword" },
        { id: "shifting-left", title: "Shifting Left — What Automated Gates Actually Catch" },
        { id: "failure-mode", title: "The Failure Mode — When Shift-Left Just Shifts the Pain" },
        { id: "balance", title: "Getting the Balance Right — Blocking vs. Advisory, and Security Champions" }
      ] },
      { id: "session-11-2", num: "11.2", title: "Secrets Management", path: "chapters/session-11-2-secrets-management/lesson.html", subtopics: [
        { id: "sprawl", title: "Secrets Sprawl Is a Structural Problem, Not a Discipline Problem" },
        { id: "what-a-vault-provides", title: "What a Vault Actually Provides Beyond \"Encrypted Storage\"" },
        { id: "failure-modes", title: "The Real Failure Modes" },
        { id: "ai-specific", title: "The AI-Specific Angle" }
      ] },
      { id: "session-11-3", num: "11.3", title: "Supply Chain Security", path: "chapters/session-11-3-supply-chain-security/lesson.html", subtopics: [
        { id: "sbom", title: "SBOM — What It Actually Answers" },
        { id: "dependency-scanning", title: "Dependency Scanning — What It Catches, and Its Real Limits" },
        { id: "model-supply-chain", title: "Model Supply-Chain Security" },
        { id: "closing-the-loop", title: "Closing the Loop — Provenance, Not Just Inventory" }
      ] },
      { id: "session-11-4", num: "11.4", title: "Prompt Injection Defense at the Infrastructure Layer", path: "chapters/session-11-4-prompt-injection-defense-at-the-infrastructure-layer/lesson.html", subtopics: [
        { id: "not-sqli", title: "Why Prompt Injection Isn't \"SQL Injection for LLMs\"" },
        { id: "application-layer", title: "The Line — What's the Application Team's Job" },
        { id: "infrastructure-layer", title: "The Line — What Belongs at the Infrastructure Layer" },
        { id: "worked-incident", title: "A Worked Incident — The Injection That Succeeded, and the Boundary That Held" }
      ] },
      { id: "session-11-5", num: "11.5", title: "FinOps for AI", path: "chapters/session-11-5-finops-for-ai/lesson.html", subtopics: [
        { id: "structurally-different", title: "Why AI Infrastructure Cost Is Structurally Different" },
        { id: "gpu-cost-optimization", title: "GPU Cost Optimization" },
        { id: "token-cost-attribution", title: "Token-Cost Attribution" },
        { id: "showback-chargeback", title: "Showback vs. Chargeback" }
      ] },
      { id: "session-11-6", num: "11.6", title: "Week 11 Lab — Mini Build Day", path: "chapters/session-11-6-week-11-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Actually Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 12 — MLOps/LLMOps Deep Dive",
    examPath: "assessments/written-exams/week-12-exam.md",
    chapters: [
      { id: "session-12-1", num: "12.1", title: "The Model Lifecycle, End to End", path: "chapters/session-12-1-the-model-lifecycle-end-to-end/lesson.html", subtopics: [
        { id: "lifecycle-stages", title: "The Lifecycle Stages and What Each Gate Actually Checks" },
        { id: "notebook-isnt-infra", title: "Why \"It Works in a Notebook\" Isn't Infrastructure" },
        { id: "six-hour-rollback", title: "The Failure Mode \u2014 atlas-freight's Six-Hour Rollback" },
        { id: "registry-lineage-policy", title: "Getting It Right \u2014 Registry, Lineage, and Re-validation as Policy" }
      ] },
      { id: "session-12-2", num: "12.2", title: "RAG & Agent Infrastructure at Scale", path: "chapters/session-12-2-rag-and-agent-infrastructure-at-scale/lesson.html", subtopics: [
        { id: "structurally-different", title: "What's Structurally Different About RAG and Agents in Production" },
        { id: "rag-operational-discipline", title: "RAG-Specific Operational Discipline" },
        { id: "lumen-support-incident", title: "The lumen-support Stale-Index Incident" },
        { id: "agent-infrastructure", title: "Agent Infrastructure \u2014 Bounding What the Model Is Allowed to Do" }
      ] },
      { id: "session-12-3", num: "12.3", title: "Fine-Tuning Pipelines in Production", path: "chapters/session-12-3-fine-tuning-pipelines-in-production/lesson.html", subtopics: [
        { id: "what-gets-versioned", title: "What a Real Fine-Tuning Pipeline Actually Versions" },
        { id: "eval-gate", title: "The Eval Gate as a First-Class Pipeline Stage" },
        { id: "ferrovia-failure", title: "The ferrovia Failure \u2014 An Aggregate Number That Hid the Only Regression That Mattered" },
        { id: "gate-policy", title: "Designing a Gate Policy That Would Have Caught It" }
      ] },
      { id: "session-12-4", num: "12.4", title: "Evaluation Pipelines as Infrastructure", path: "chapters/session-12-4-evaluation-pipelines-as-infrastructure/lesson.html", subtopics: [
        { id: "eval-as-infrastructure", title: "What \"Eval as Infrastructure\" Actually Means" },
        { id: "golden-set-staleness", title: "Golden-Set Staleness as Its Own Operational Risk" },
        { id: "north-relay-incident", title: "The north-relay Failure, in Full" },
        { id: "designing-eval-infrastructure", title: "Designing Real Eval Infrastructure" }
      ] },
      { id: "session-12-5", num: "12.5", title: "Model Retirement & Deprecation", path: "chapters/session-12-5-model-retirement-and-deprecation/lesson.html", subtopics: [
        { id: "retirement-as-process", title: "Retirement Is a Real Process, Not \"Stop Working On It\"" },
        { id: "dependency-audit", title: "The Dependency-Audit-Before-Announcing Discipline" },
        { id: "failure-mode", title: "The Failure Mode \u2014 vertex-analytics's Two-Part Incident" },
        { id: "designing-deprecation", title: "Designing a Real Deprecation Process" }
      ] },
      { id: "session-12-6", num: "12.6", title: "Week 12 Lab — Mini Build Day", path: "chapters/session-12-6-week-12-lab-mini-build-day/lesson.html", subtopics: [
        { id: "system-design", title: "System Design: What the Finished Build Actually Looks Like" },
        { id: "the-build", title: "The Build, Step by Step" },
        { id: "done-well", title: "\"Done Well\" vs. \"Done Technically\"" },
        { id: "reflection", title: "Reflection: What Clicked, What's Fuzzy" }
      ] }
    ]
  },
  {
    title: "Week 13 — Capstone, Case Studies & Career Prep",
    examPath: "assessments/written-exams/week-13-exam.md",
    chapters: [
      { id: "session-13-1", num: "13.1", title: "Capstone Kickoff", path: "chapters/session-13-1-capstone-kickoff/lesson.html", subtopics: [
        { id: "real-scope", title: "Why Capstones Need a Real Scope, Not a Cool Idea" },
        { id: "corvus-desk-brief", title: "The corvus-desk Brief" },
        { id: "milestones", title: "The Four Milestones and the Definition of Done" },
        { id: "wave-9", title: "The Failure Mode — the wave-9 Cohort That Scoped Nothing" }
      ] },
      { id: "session-13-2", num: "13.2", title: "Real-World Case Study Day I", path: "chapters/session-13-2-real-world-case-study-day-i/lesson.html", subtopics: [
        { id: "reading-case-studies", title: "How to Read a Case Study Like an Interviewer Would" },
        { id: "halcyon-incident", title: "Case Study — halcyon-retail's Flash-Sale Autoscaling Failure" },
        { id: "root-cause", title: "Naming the Root Cause, Not Just the Symptom" },
        { id: "the-fix", title: "The Fix, and What It Generalizes To" }
      ] },
      { id: "session-13-3", num: "13.3", title: "Capstone Build Day I", path: "chapters/session-13-3-capstone-build-day-i/lesson.html", subtopics: [
        { id: "build-day", title: "What a Build Day Actually Means" },
        { id: "m1-reference-build", title: "M1 Reference Build — Core Service, Provisioned and Deployed" },
        { id: "m2-reference-build", title: "M2 Reference Build — Agent Tool-Use, Bounded" },
        { id: "skipped-gitops", title: "The Failure Mode — a Corvus-Desk Team That Skipped the Discipline" }
      ] },
      { id: "session-13-4", num: "13.4", title: "Real-World Case Study Day II + Capstone Build Day II", path: "chapters/session-13-4-real-world-case-study-day-ii-and-capstone-build-day-ii/lesson.html", subtopics: [
        { id: "meridian-incident", title: "Case Study — meridian-health's Nine-Day Stale Index" },
        { id: "the-fix", title: "The Fix, and Why It's an Observability Problem First" },
        { id: "m3-observability-security", title: "corvus-desk's M3 — Observability and Security" },
        { id: "m3-cost-attribution", title: "corvus-desk's M3 — Cost Attribution, Worked" }
      ] },
      { id: "session-13-5", num: "13.5", title: "Mock Technical & System-Design Interviews (AI Architect Track)", path: "chapters/session-13-5-mock-technical-and-system-design-interviews/lesson.html", subtopics: [
        { id: "what-it-tests", title: "What an AI Architect Interview Actually Tests" },
        { id: "system-design-structure", title: "The System-Design Interview Structure" },
        { id: "behavioral", title: "Behavioral Questions for This Track" },
        { id: "worked-walkthrough", title: "A Worked Mock Walkthrough" }
      ] },
      { id: "session-13-6", num: "13.6", title: "Capstone Demo Day & Program Wrap", path: "chapters/session-13-6-capstone-demo-day-and-program-wrap/lesson.html", subtopics: [
        { id: "m4-eval-gate", title: "M4 — Eval Gate and Canary, the Reference Build" },
        { id: "demo-day", title: "Demo Day, Structured" },
        { id: "done-rubric", title: "The \"Done\" Rubric" },
        { id: "retro-and-close", title: "The Retro, and Closing the 13-Week Arc" }
      ] }
    ]
  }
];
