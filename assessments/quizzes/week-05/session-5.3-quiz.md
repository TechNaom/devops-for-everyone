# Session 5.3 Quiz: ConfigMaps, Secrets & Configuration Management

Six questions, mixed format. Answer from memory first — the answer key is a
separate file so you can self-check honestly.

---

**1. (Multiple choice)** Which statement about a Kubernetes Secret is
accurate?

A. Secret values are encrypted with a per-cluster key automatically, with no configuration required.
B. Secret values are base64-encoded, which is a reversible encoding, not encryption — real protection depends on RBAC and, ideally, encryption at rest for etcd.
C. Secret values are only readable from inside the Pod that consumes them, by design.
D. A Secret and a ConfigMap differ in that only Secrets can be mounted as a volume.

---

**2. (Short answer)** You update a ConfigMap that a running Deployment
consumes via `envFrom` in its Pod spec. Do the already-running Pods pick up
the new values immediately? Explain why or why not, and name what *would*
need to change about how the Pod consumes that ConfigMap for a live update
to be possible without a restart.

---

**3. (Scenario)** A Pod's status shows `CreateContainerConfigError`. You run
`kubectl describe pod <name>` and see, in the Events section, a message
about a key not being found in a referenced Secret. Walk through what you'd
check next, in order, to find and fix the root cause.

---

**4. (Multiple choice)** Which of the following is the most accurate
statement about why a raw Kubernetes Secret is often not sufficient for a
production credential on its own?

A. Kubernetes Secrets can only store strings under 64 characters, which is too short for most real credentials.
B. Secrets can't be referenced from a Deployment's Pod spec, only from a StatefulSet.
C. Base64 encoding provides no cryptographic protection, so real protection requires RBAC restricting who can read Secret objects and (ideally) encryption at rest for etcd — neither of which is automatic — which is why production systems often layer an external secrets manager in front of Secrets instead.
D. Secrets are deleted automatically after 24 hours unless renewed.

---

**5. (Short answer)** Explain, in your own words, why rebuilding a container
image just to change a single configuration value (say, a log level)
undermines the build-once-deploy-many principle from Week 4.

---

**6. (Scenario)** You're designing the configuration strategy for an app
that needs to run in dev, staging, and prod with different database
hostnames and different feature-flag values in each environment, but you
want to reuse the *exact same* Deployment YAML across all three. Describe
an approach that achieves this, naming specifically what would differ
between environments and what would stay identical.

---

[Answer key](../../answer-keys/week-05/session-5.3-quiz-answers.md)
