# DevOps for Everyone

Free, job-ready DevOps program for developers and architects, scoped for
the AI era — 13 weeks, 78 sessions covering Linux, CI/CD, containers,
Kubernetes, Infrastructure as Code, GitOps, cloud/platform engineering,
observability & SRE, security/FinOps, and MLOps/LLMOps. Includes lesson
docs, hands-on exercises, quizzes, and interview prep.

## What this is

A cohort-style program that takes developers and architects — one track,
layered by depth — from core DevOps practice through to running AI
infrastructure in production:

- Linux, networking, and scripting fundamentals
- CI/CD pipelines and testing automation (including CI for ML)
- Containers and Kubernetes, from first principles to production scale
- Infrastructure as Code (Terraform) and GitOps
- Cloud and internal platform engineering, including AI-platform building blocks
- Observability, SRE practice, and incident response — for both standard services and AI systems
- Security, compliance, cost, and FinOps — including AI-specific concerns (GPU cost, prompt-injection defense at the infra layer)
- MLOps/LLMOps: model lifecycle, RAG/agent infrastructure at scale, fine-tuning pipelines, evaluation as infrastructure

Every session ships with a **lesson**, a **quiz**, hands-on **exercises**
(Core path) and a harder **project** (Pro path), plus **interview
questions**. The program closes with a real-world **capstone** and
**AI Architect interview prep**.

## Program structure

| Week | Theme |
|---|---|
| 1 | Foundations & DevOps Culture |
| 2 | Linux, Networking & Scripting for DevOps |
| 3 | Continuous Integration |
| 4 | Containers Deep Dive |
| 5 | Kubernetes Fundamentals |
| 6 | Kubernetes at Production Scale |
| 7 | Infrastructure as Code |
| 8 | Continuous Delivery & GitOps |
| 9 | Cloud & AI Platform Engineering |
| 10 | Observability & SRE for AI Systems |
| 11 | Security, Compliance, Cost & FinOps for AI |
| 12 | MLOps/LLMOps Deep Dive |
| 13 | Capstone, Case Studies & Career Prep |

Full session-by-session breakdown: [`docs/curriculum/CURRICULUM_MAP.md`](docs/curriculum/CURRICULUM_MAP.md)

**Live UI:** <https://technaom.github.io/devops-for-everyone/> (once first published)

## Repo structure

```
devops-for-everyone/
├── docs/
│   └── curriculum/          → master curriculum map
├── weeks/
│   └── week-01-foundations/
│       └── session-1.1-....md      → source chapter markdown
├── chapters/
│   └── session-1-1-.../             → converted interactive UI (lesson/quiz/exercises/project/interview-questions)
├── codebase/
│   ├── exercises/            → starter code learners work from
│   └── solutions/            → reference solutions
├── assessments/
│   ├── quizzes/
│   ├── answer-keys/
│   ├── interview-questions/
│   └── written-exams/
├── assets/                   → shared site engine (style.css, quiz-engine.js, sidebar.js, chapters-data.js)
└── index.html
```

## Status

Curriculum fully planned (13 weeks / 78 sessions). Content build in
progress, week by week — same process used for
[`genai-for-everyone`](https://github.com/TechNaom/genai-for-everyone):
write the chapter markdown + quiz + answer key + exercises + solutions,
then convert to the interactive UI template.

## License

MIT.
