# DevOps for Everyone — Curriculum Map

**13 weeks, 78 sessions.** One track, layered by depth: every session covers
the concept a working developer needs, then extends into the trade-off
and scale questions an architect owns — Core path / Pro path, same
convention as the rest of the "-for-everyone" series.

This program is deliberately titled **DevOps for Everyone** but scoped as
**AI-era infrastructure practice** — every week keeps the real DevOps
fundamentals (nobody skips Linux, Kubernetes, or Terraform) but layers in
what changes once GPUs, models, and LLM-serving are part of the platform.
That's the throughline distinguishing this from a generic DevOps bootcamp.

---

## Week 1 — Foundations & DevOps Culture
| # | Title | Core concept |
|---|---|---|
| 1.1 | What DevOps Actually Is (and Isn't) | The Three Ways; breaking the dev/ops wall; where "AI-era" changes the picture |
| 1.2 | The Software Delivery Lifecycle, End to End | Commit → build → test → deploy → operate, and where DevOps practice intervenes at each stage |
| 1.3 | Version Control at Scale | Trunk-based development vs. GitFlow; monorepo vs. polyrepo trade-offs |
| 1.4 | The ML/AI Lifecycle vs. the Software Lifecycle | Where MLOps diverges from DevOps — data, experiments, non-determinism |
| 1.5 | Blameless Postmortems & the DevOps Culture Shift | Psychological safety; incident review discipline that actually changes behavior |
| 1.6 | Week 1 Lab — Mini Build Day | Stand up a trunk-based repo with branch protection + a documented incident-review template |

## Week 2 — Linux, Networking & Scripting for DevOps
| # | Title | Core concept |
|---|---|---|
| 2.1 | The Linux Toolbox Every DevOps Engineer Actually Uses | Processes, systemd, file permissions, package management |
| 2.2 | Networking Fundamentals | TCP/IP, DNS, load balancers — from a systems-operations perspective |
| 2.3 | Shell Scripting for Automation | Bash patterns that don't quietly break in production |
| 2.4 | Python for Ops | Operational tooling — CLIs and automation scripts, not application code |
| 2.5 | GPU & CUDA Environment Basics | What AI infra adds on top of standard Linux ops: drivers, `nvidia-smi`, CUDA toolkit versioning |
| 2.6 | Week 2 Lab — Mini Build Day | Bash+Python toolkit auditing a host's readiness for a standard service AND a GPU workload |

## Week 3 — Continuous Integration
| # | Title | Core concept |
|---|---|---|
| 3.1 | What CI Actually Buys You | The testing pyramid; fast feedback loops as the actual product of CI |
| 3.2 | Designing a Build Pipeline | Stages, caching, artifact management |
| 3.3 | Testing Automation in CI | Unit/integration/contract tests; managing flaky tests honestly |
| 3.4 | CI for Machine Learning | Data/model versioning, model validation gates, reproducible training runs |
| 3.5 | Pipeline-as-Code | GitHub Actions / GitLab CI internals; reusable workflows |
| 3.6 | Week 3 Lab — Mini Build Day | CI pipeline testing a Python service AND validating a model artifact before merge |

## Week 4 — Containers Deep Dive
| # | Title | Core concept |
|---|---|---|
| 4.1 | Why Containers, Really | The isolation problem containers solve; namespaces/cgroups intuition |
| 4.2 | Writing Production-Grade Dockerfiles | Multi-stage builds, layer caching, image-size discipline |
| 4.3 | Container Security | Image scanning, minimal base images, non-root users, supply-chain basics |
| 4.4 | Packaging Large Model Artifacts | The specific challenge of shipping multi-GB model weights in containers |
| 4.5 | Container Registries | Private registries, image promotion pipelines, retention policy |
| 4.6 | Week 4 Lab — Mini Build Day | Containerize a small inference service: multi-stage build + security scan + registry push |

## Week 5 — Kubernetes Fundamentals
| # | Title | Core concept |
|---|---|---|
| 5.1 | Kubernetes' Actual Job | The control-loop / desired-state model, and why it exists |
| 5.2 | Pods, Deployments & Services | The core objects, from first principles |
| 5.3 | ConfigMaps, Secrets & Configuration Management | Keeping configuration out of images |
| 5.4 | Scheduling AI Workloads | Resource requests/limits; GPU resource scheduling basics |
| 5.5 | Debugging a Broken Deployment | A real, worked troubleshooting session |
| 5.6 | Week 5 Lab — Mini Build Day | Deploy a small multi-service app, including one GPU-requesting pod, to a local cluster |

## Week 6 — Kubernetes at Production Scale
| # | Title | Core concept |
|---|---|---|
| 6.1 | Cluster Networking & the CNI | How pod networking actually works |
| 6.2 | Storage in Kubernetes | Persistent volumes, storage classes, stateful workloads |
| 6.3 | Autoscaling | HPA/VPA/cluster autoscaler — and autoscaling inference workloads specifically |
| 6.4 | Model Serving Patterns | KServe/Triton/Seldon-style architecture; why serving isn't "just another deployment" |
| 6.5 | Multi-Tenancy on Shared GPU Clusters | Namespaces, quotas, fair scheduling for expensive hardware |
| 6.6 | Week 6 Lab — Mini Build Day | Autoscaling model-serving deployment on a simulated shared cluster with quota limits |

## Week 7 — Infrastructure as Code
| # | Title | Core concept |
|---|---|---|
| 7.1 | Why Infrastructure as Code | Drift; the "it works on my cloud console" problem |
| 7.2 | Terraform Fundamentals | Providers, resources, state |
| 7.3 | Modules & Reusable Infrastructure | Designing a module library a team can actually share |
| 7.4 | State Management at Scale | Remote state, locking, multi-environment state strategy |
| 7.5 | Provisioning GPU Clusters & Cost-Aware IaC | Spot instances, GPU quota requests, tagging for cost attribution |
| 7.6 | Week 7 Lab — Mini Build Day | Terraform module provisioning a small cluster with a cost-tagging policy baked in |

## Week 8 — Continuous Delivery & GitOps
| # | Title | Core concept |
|---|---|---|
| 8.1 | CD vs. CI | Where the line actually is, and why teams blur it |
| 8.2 | Deployment Strategies | Blue-green, canary, rolling — real trade-offs, not just definitions |
| 8.3 | GitOps Principles | Declarative desired state in Git as the single source of truth |
| 8.4 | ArgoCD / Flux in Practice | A worked GitOps deployment |
| 8.5 | Progressive Delivery for Models | Canary rollout and shadow testing for a new model/LLM version specifically |
| 8.6 | Week 8 Lab — Mini Build Day | GitOps-managed canary rollout for two versions of a small service |

## Week 9 — Cloud & AI Platform Engineering
| # | Title | Core concept |
|---|---|---|
| 9.1 | Cloud Architecture Fundamentals | Compute/network/storage/IAM — a vendor-agnostic mental model |
| 9.2 | Landing Zones & Account Structure | How real orgs structure multi-account cloud environments |
| 9.3 | Platform Engineering | What an "internal developer platform" actually is, and why it exists |
| 9.4 | Building Blocks of an AI Platform | Model registries, feature stores, vector-DB infrastructure |
| 9.5 | The LLM Gateway / Routing Layer | Routing, caching, and rate-limiting LLM calls organization-wide |
| 9.6 | Week 9 Lab — Mini Build Day | Design and partially implement a minimal internal AI platform: registry + gateway + one served model |

## Week 10 — Observability & SRE for AI Systems
| # | Title | Core concept |
|---|---|---|
| 10.1 | The Three Pillars | Metrics, logs, traces — what each is actually for |
| 10.2 | Instrumenting a Service | Real instrumentation, not just theory |
| 10.3 | SLOs, SLAs & Error Budgets | The actual math, and the actual conversations they enable |
| 10.4 | Observability for AI Systems | Token-cost tracking, latency percentiles per model, drift/hallucination monitoring |
| 10.5 | Incident Response & Chaos Engineering | Running a game day; on-call discipline |
| 10.6 | Week 10 Lab — Mini Build Day | Instrument a small AI service with metrics/logs/traces and define its first SLO |

## Week 11 — Security, Compliance, Cost & FinOps for AI
| # | Title | Core concept |
|---|---|---|
| 11.1 | DevSecOps Fundamentals | Shifting security left without shifting all the pain left too |
| 11.2 | Secrets Management | Vaults, rotation, real failure modes |
| 11.3 | Supply Chain Security | SBOM, dependency scanning, and model supply-chain security specifically |
| 11.4 | Prompt Injection Defense at the Infrastructure Layer | What belongs in infra vs. in the application |
| 11.5 | FinOps for AI | GPU cost optimization, token-cost attribution, showback/chargeback models |
| 11.6 | Week 11 Lab — Mini Build Day | Cost-attribution dashboard for a multi-team shared GPU cluster |

## Week 12 — MLOps/LLMOps Deep Dive
| # | Title | Core concept |
|---|---|---|
| 12.1 | The Model Lifecycle, End to End | From experiment to retirement |
| 12.2 | RAG & Agent Infrastructure at Scale | What changes operationally once RAG/agents are in production |
| 12.3 | Fine-Tuning Pipelines in Production | Versioning, evaluation gates, rollback |
| 12.4 | Evaluation Pipelines as Infrastructure | Treating eval as a first-class pipeline stage, not a notebook |
| 12.5 | Model Retirement & Deprecation | The unglamorous but real operational discipline |
| 12.6 | Week 12 Lab — Mini Build Day | End-to-end mini LLMOps pipeline: fine-tune trigger → eval gate → canary → promote |

## Week 13 — Capstone, Case Studies & Career Prep
| # | Title | Core concept |
|---|---|---|
| 13.1 | Capstone Kickoff | Scoping an AI-platform capstone project |
| 13.2 | Real-World Case Study Day I | Trigger, root cause and contributing factors; a sale day that scaled on the wrong number |
| 13.3 | Capstone Build Day I | A complete worked build: one service from code, one agent with limits, both reproducible from nothing |
| 13.4 | Real-World Case Study Day II + Capstone Build Day II | An index that was old for nine days; adding observability, security and cost to the capstone |
| 13.5 | Mock Technical & System-Design Interviews (AI Architect track) | Five steps for a design question; telling real stories, also one that went wrong |
| 13.6 | Capstone Demo Day & Program Wrap | The last gate, a demo in four parts, and a look back at all 13 weeks |

---

## Per-session deliverable structure (same as the rest of the "-for-everyone" series)

1. **Lesson** — micro-textbook chapter, Core-path concept + Pro-path (architect-depth) extension in every "Part"
2. **Quiz** — instant-check fill-in-the-blank
3. **Exercises** — Core path, hands-on
4. **Project** — Pro path, harder/architect-facing build
5. **Interview Questions** — strong-answer / red-flag / follow-up format

## Status

All 13 weeks (78 sessions) built: lesson, quiz, exercises, project, and
interview questions for every session, converted into the site template.
The 13-week arc — foundations through capstone — is complete.

Each week has a written exam with answers and points (`assessments/written-exams/`), built by
`tools/exams.py` from `tools/exams.json`.

Known gap: the per-week files `assessments/interview-questions/week-NN-interview-qs.md` were never
built. The `interview-questions.html` of each session covers that material instead.
