# Session 5.3 Quiz — Answer Key

---

**1. Answer: B.**
Secret values are base64-encoded, not encrypted, by default. Base64 is a
reversible, publicly-known encoding scheme — anyone can decode it with a
one-line command, no key required. Real protection comes from RBAC
restricting which identities can read Secret objects, plus (if configured)
encryption at rest for the etcd datastore that actually persists the Secret.
Neither is automatic. (A) is wrong because there's no automatic
per-cluster encryption unless `EncryptionConfiguration` is explicitly
configured. (C) is wrong — anyone with read access to the Secret object via
the API server (subject to RBAC) can read it, not just the consuming Pod.
(D) is wrong — both ConfigMaps and Secrets support both environment-variable
and volume-mount consumption.

**2. Answer.**
No — Pods already running with the ConfigMap wired in via `envFrom` (or
`env`) keep their *old* environment variable values. Environment variables
are set once, when the container process is created, and nothing in Linux
lets another process reach in and modify a running process's environment
afterward. For live updates without a restart, the ConfigMap would need to
be consumed as a **mounted volume** instead — the kubelet periodically syncs
mounted ConfigMap volumes, updating the files in place when the underlying
ConfigMap changes, typically within roughly a minute. Even then, the
application itself must actually re-read or watch that file for the change
to take effect; mounting alone doesn't make an app that reads its config
once at startup pick up updates.

**3. Answer.**
First, read the exact wording of the Events message in `kubectl describe
pod` — it names which Secret and which key it expected but couldn't find.
Second, check the actual Secret object with `kubectl get secret <name> -o
yaml` (or `-o jsonpath` for a specific key) to see what keys really exist in
its `data` map. Third, compare that against the Pod spec's `secretKeyRef`
(or `envFrom`/`configMapRef` equivalent for a ConfigMap-sourced version of
the same failure) to find the mismatch — a typo'd key name, a different
case, or a Secret that was updated/recreated without the matching key.
Fourth, fix whichever side is wrong (usually the Pod spec's referenced key
name, to match what the Secret actually defines) and re-apply, then confirm
the Pod transitions out of `CreateContainerConfigError`.

**4. Answer: C.**
Base64 provides no cryptographic protection at all — it's a reversible
encoding, not a cipher. Real protection for a Secret requires RBAC limiting
who can read Secret objects, and ideally encryption at rest configured for
etcd, and neither is on by default in most cluster setups. That gap is
exactly why production systems commonly layer an external secrets manager
(Vault, cloud-provider equivalents) in front of raw Kubernetes Secrets,
syncing credentials in at deploy time with rotation and audit logging a bare
Secret object doesn't provide. (A), (B), and (D) are all fabricated
constraints that don't exist in real Kubernetes Secret behavior.

**5. Answer.**
Build-once-deploy-many means the exact same image artifact — the same bytes
that were tested and scanned — is what runs in every environment, so you
can trust that what you tested is what's actually running in production. If
changing a config value (like a log level) requires rebuilding the image,
you're forced into one of two bad outcomes: bake a separate image per
environment (so "the staging image" and "the prod image" are no longer
actually the same artifact being promoted, defeating the whole point of
testing one build and promoting it unchanged), or bake a "smart" entrypoint
that tries to detect its environment and branch behavior at runtime (which
just relocates the config problem into fragile shell-script guesswork
instead of solving it). The correct alternative is keeping the image
environment-agnostic and injecting configuration at deploy time via
ConfigMaps and Secrets, so the same image is genuinely the same artifact
everywhere, and only the injected configuration differs.

**6. Answer.**
Keep one Deployment YAML that references a ConfigMap and Secret by a fixed,
environment-independent *name* (e.g., `app-config`, `app-db-secret`) via
`envFrom`/`secretKeyRef`, never inlining environment-specific values
directly into the Deployment manifest itself. What differs between dev,
staging, and prod is the *content* of the ConfigMap/Secret objects deployed
into each environment's namespace or cluster — the same key names
(`DB_HOST`, `FEATURE_NEW_PRICING`, etc.) but different values per
environment — typically managed as separate ConfigMap/Secret manifests (or
overlays, e.g. Kustomize bases/overlays) per environment, applied alongside
the identical Deployment YAML. What stays identical: the Deployment's
`image`, its container spec, its resource requests, and the *names* it
references for config/secrets. What changes: only the data behind those
names, sourced and applied separately per environment. This is exactly the
mechanism that makes "one image, many environments" concretely achievable
rather than aspirational.
