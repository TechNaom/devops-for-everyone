# Session 9.3 Quiz — Answer Key: Platform Engineering

**Q1. Answer: B.**
Most of the infrastructure complexity Weeks 4–9 covered — the shape of a CI/CD pipeline, the shape of a Kubernetes deployment, the shape of the IAM role a service needs — is the same for every team's service. Having every team independently learn and re-solve that same problem doesn't produce ten thoughtful, differentiated solutions; it produces ten slightly different, often subtly misconfigured versions of the same thing, because getting the infrastructure right was never any individual team's actual job. A is false — this is a cognitive-load and consistency argument, not a cost argument. C and D are false — the point isn't that engineers can't learn these tools, it's that having every engineer independently learn identical, repeated complexity doesn't scale even when they're capable of it.

**Q2. Model answer:**
A paved road is a self-service interface — a CLI, a portal, reusable Terraform modules — that absorbs infrastructure complexity a platform team has already solved once, correctly, so product engineers interact with a much simpler surface. For a new service, it's supposed to reduce the need for the requesting engineer to personally understand and correctly configure the Kubernetes manifests, the CI/CD pipeline, the IAM role scoping, and the DNS entry — instead, "give me a new service" through the paved road provisions all of that automatically and consistently, rather than every team hand-rolling and likely misconfiguring the same stack independently.

**Q3. Answer: indirection.**

**Q4. Answer: C.**
A platform's value is measured by whether people actually choose to use it, not by how elegant its abstraction looks in a design doc. The self-service interface is the product, and like any product it survives on being genuinely easier to use than the alternative — if it isn't, engineers route around it regardless of how well-architected it is (A), how much executive backing it has (B), or how many options it technically supports (D). None of those guarantee actual adoption, which is the real measure.

**Q5. Model answer:**
The team is very likely to build an unofficial workaround anyway — quietly hand-rolling their own infrastructure outside the platform, because their genuinely unusual requirement doesn't stop existing just because the platform refuses to accommodate it. Blocking every alternative usually backfires because it doesn't remove the need for an off-road option, it just removes the platform team's visibility into when that need arises — the workaround still happens, except now it's unreviewed, undocumented, and invisible to the very team responsible for infrastructure consistency, which is a worse outcome than an explicit, more-scrutinized escape hatch the platform team knows about and can review.

**Q6. Model answer:**
A generic platform built around deploying stateless web services is missing, at minimum: model deployment support (loading and warming up a multi-gigabyte model artifact, health-checking a process that doesn't simply bind to an HTTP port the way a typical web service does) and GPU scheduling (a fundamentally different, scarcer, more expensive resource-allocation problem than scheduling CPU-only workloads). It's also generally missing the AI-specific infrastructure building blocks — model registries, feature stores, and vector-database infrastructure — that Session 9.4 covers, none of which a stateless-web-service-only platform was ever built to provide.
