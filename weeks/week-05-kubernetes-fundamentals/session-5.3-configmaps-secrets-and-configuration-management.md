# Session 5.3: ConfigMaps, Secrets & Configuration Management

**Week:** 5 — Kubernetes Fundamentals
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Session 5.2 gave you Pods, Deployments, and Services — the objects that get your application's code running and reachable. This chapter is about something that sounds almost too small to deserve its own session: where does the *configuration* that code needs — a database hostname, a log level, a feature flag, a password — actually come from?

The lazy answer is "bake it into the image." Week 4 spent an entire week convincing you that's exactly the discipline you're supposed to be building away from. If you're tempted to hardcode `LOG_LEVEL=debug` or a database connection string into a `Dockerfile`, this chapter is where that temptation gets a real, mechanical alternative: Kubernetes ships two first-class objects, **ConfigMaps** and **Secrets**, whose entire job is to hold configuration outside your image and hand it to a container at run time. You'll also get the single most commonly misunderstood fact in this whole area, stated as plainly as possible: a Kubernetes Secret is not encrypted by default. Walking away from this chapter believing otherwise is worse than not having taken it at all.

---

## Part 1: Why Configuration Doesn't Belong in the Image

Go back to Week 4's build-once-deploy-many principle for a second. The entire point of that discipline was: you build a container image exactly once, scan it, sign it, push it to a registry — and then that *exact same set of bytes* is what runs in dev, what runs in staging, and what runs in production. Nobody rebuilds the image between environments. If you ever find yourself rebuilding an image just to promote it from staging to prod, something has gone wrong with your pipeline, because a rebuild is an opportunity for the bits to differ, silently, between the version you tested and the version you shipped.

Now ask: what's different between your dev, staging, and prod deployments of the same service? Almost never the code. Almost always the configuration — which database to talk to, which log level to run at, which feature flags are on, which API keys to use. If that configuration is hardcoded into the image (an environment variable set with `ENV` in the `Dockerfile`, or a config file `COPY`'d in at build time), you have exactly two bad options: bake three different images, one per environment — which quietly breaks build-once-deploy-many, because now "the prod image" and "the staging image" are different artifacts that were never actually the same thing being promoted — or bake one image with a "smart" entrypoint script that tries to detect which environment it's in and branch its own behavior, which just relocates the problem into shell-script guesswork instead of solving it.

The correct shape is: **the image is environment-agnostic, and configuration is injected at deploy time.** The same image, unchanged, gets handed different configuration depending on where it's deployed. This is precisely the extension of the [twelve-factor app](https://12factor.net/config) idea that "config varies substantially across deploys, code does not" — and Kubernetes gives you exactly the objects to make that mechanical rather than aspirational: ConfigMaps for configuration that isn't sensitive, and Secrets for configuration that is.

<div class="real-world-note">
It's worth being honest about scope here, too, since this is a Core-vs-Pro distinction that shows up constantly in real platform teams. A developer shipping one service needs to know: "put non-sensitive config in a ConfigMap, put sensitive config in a Secret, wire both into my Pod spec." An architect designing the platform those services run on needs to additionally decide: how many ConfigMaps per environment, whether config lives in the same Git repo as the Deployment YAML or a separate one, and — the much bigger question this chapter only introduces and Week 11 covers properly — whether raw Kubernetes Secrets are even good enough for this organization's threat model, or whether an external secrets manager needs to sit in front of them. Same objects, two very different levels of responsibility for them.
</div>

---

## Part 2: ConfigMaps — Non-Sensitive Configuration as a First-Class Object

A **ConfigMap** is a Kubernetes API object that holds configuration data as key-value pairs (or whole files, as string blobs), stored in `etcd` alongside every other cluster object, and referenced by name from a Pod spec. It is deliberately unopinionated about the *shape* of the data it holds — a ConfigMap can hold a single short string like a log level, or an entire `nginx.conf` file's contents as one value.

Here's a ConfigMap holding two pieces of non-sensitive configuration for a small app — a feature flag and a log level:

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: invoice-api-config
  namespace: default
data:
  LOG_LEVEL: "info"
  FEATURE_NEW_PRICING: "true"
```

`data` is a flat map of string keys to string values (or, for the file-mount pattern below, keys that look like filenames mapped to entire file contents as their value). That's the whole object. Nothing here is encrypted, obfuscated, or access-restricted beyond ordinary Kubernetes RBAC — which is exactly right, because nothing in it is sensitive.

### Consuming a ConfigMap: environment variables

The most common way to get a ConfigMap's values into a running container is as environment variables, wired up in the Pod spec's `env` (one key at a time) or `envFrom` (the whole ConfigMap at once):

```yaml
    envFrom:
    - configMapRef:
        name: invoice-api-config
```

Every key in `invoice-api-config` becomes an environment variable inside the container, visible to the application exactly the way any other environment variable would be — `os.environ["LOG_LEVEL"]` in Python, `process.env.LOG_LEVEL` in Node, whatever your language's convention is.

### Consuming a ConfigMap: mounted as a volume

The other real mechanism is mounting the ConfigMap as a **volume** — each key in `data` becomes a file inside a directory in the container's filesystem, and the key's value becomes that file's contents:

```yaml
    volumeMounts:
    - name: config-volume
      mountPath: /etc/invoice-api
  volumes:
  - name: config-volume
    configMap:
      name: invoice-api-config
```

The application then reads `/etc/invoice-api/LOG_LEVEL` and `/etc/invoice-api/FEATURE_NEW_PRICING` as ordinary files. This pattern is especially natural for configuration that's more naturally file-shaped in the first place — a whole `nginx.conf`, a `logging.yaml`, a TLS trust bundle — rather than a handful of short scalar values.

### The real trade-off between the two mechanisms

This is worth being precise about, because it's a genuinely different runtime behavior, not just a styling preference:

- **Environment variables are read once, at container start.** The kernel populates a process's environment when it's created, and nothing in Linux lets another process reach in and change a running process's environment variables afterward. If you update the ConfigMap in the API server, a Pod already running with `envFrom` keeps the *old* values until that Pod is restarted (or replaced by a rollout). Simple, predictable, but static.
- **Mounted ConfigMap volumes can update live, without a Pod restart, for most ConfigMaps.** The kubelet periodically syncs mounted ConfigMap volumes, and when the underlying ConfigMap object changes, the files inside the mounted directory get updated in place — typically within about a minute, depending on the kubelet's sync period and caching settings — with no Pod restart required. Whether your *application* actually notices is a separate question: an app that reads a config file once at startup and never looks at it again won't behave any differently just because the file on disk changed underneath it; only an app that re-reads the file (or watches it with something like `inotify`) benefits from this.

So the actual decision isn't "which is better" in the abstract — it's: does this specific piece of configuration need to change without a rollout, and does the application actually watch for that change? A log level you want an on-call engineer to bump from `info` to `debug` at 2 a.m. without redeploying anything is a strong argument for a mounted file plus an app that watches it. A value that's genuinely fine to only take effect on the next rollout — most feature flags, most one-time startup settings — is simpler and more predictable as an environment variable, precisely *because* it's static: you know exactly which config version a given running Pod has, matching the Pod's own immutability story from Week 4.

<div class="real-world-note">
One more mechanical detail worth knowing before you build the exercise: a Pod referencing a ConfigMap or Secret that doesn't exist yet won't fail immediately at <code>kubectl apply</code> time for the Deployment itself — the Deployment object is accepted, but the Pod it tries to create gets stuck. Its status shows <code>CreateContainerConfigError</code> (for a missing key referenced via <code>env</code>) or the Pod stays in <code>ContainerCreating</code> indefinitely (for a missing ConfigMap/Secret referenced via a volume mount). <code>kubectl describe pod &lt;name&gt;</code> is where that specific failure reason shows up, in the Events section at the bottom — the exercise later in this session puts you through exactly this failure mode.
</div>

---

## Part 3: Secrets — What They Actually Are, and What They Are NOT

A **Secret** is structurally almost identical to a ConfigMap — same `data` map of keys to values, same reference-by-name from a Pod spec, same `env`/`envFrom`/volume-mount consumption patterns. The difference is intent: a Secret is meant for sensitive values — passwords, API tokens, TLS private keys, anything you wouldn't want casually readable.

Here's a Secret holding a database password:

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: invoice-api-db-secret
  namespace: default
type: Opaque
data:
  DB_PASSWORD: c3VwZXJzZWNyZXRwYXNzMTIz
```

Notice `data`, not a plaintext value — Secret values are stored **base64-encoded**. `c3VwZXJzZWNyZXRwYXNzMTIz` decodes to `supersecretpass123`. You can do that decode yourself, right now, with `echo "c3VwZXJzZWNyZXRwYXNzMTIz" | base64 -d`, no key, no password, no special tooling — because base64 is not a cipher. It's an *encoding*, a reversible way of representing arbitrary bytes as printable ASCII text, exactly the same category of transformation as writing a number in hexadecimal instead of decimal. It carries zero cryptographic protection whatsoever.

<div class="what-is">
<span class="label">What is... the actual difference between "encoded" and "encrypted"?</span>
<strong>Encoding</strong> (base64, hex, URL-encoding) transforms data into a different, standardized representation with no secret material involved — anyone who knows the encoding scheme (which is public, standardized, and built into every scripting language and a dozen command-line tools) can reverse it instantly. <strong>Encryption</strong> transforms data using a secret key, such that reversing it requires possessing that key — without the key, recovering the original data is computationally infeasible. Base64-encoding a password protects it from literally nothing except a human accidentally eyeballing it and immediately recognizing the plaintext in a terminal scrollback. It does not protect it from anyone with read access to the Secret object, anyone with a copy of the underlying <code>etcd</code> data, or anyone who can run <code>kubectl get secret ... -o jsonpath='{.data.DB_PASSWORD}'</code> and pipe it through <code>base64 -d</code>.
</div>

This is the single most important, and most commonly misunderstood, fact in this entire chapter, so it's worth stating it three different ways so it actually sticks: **a Kubernetes Secret object, on its own, is not a security control.** It is a naming and API convention that signals "this value is sensitive" and gives Kubernetes tooling (like `kubectl` hiding Secret values by default in some views, or controllers that know not to log them) a hook to treat it more carefully than a ConfigMap — but the actual security of a Secret depends entirely on two things that are *not* automatic:

1. **RBAC restricting who can `get`/`list` Secret objects.** If any authenticated user or service account in the namespace can run `kubectl get secret invoice-api-db-secret -o yaml`, the base64 encoding buys you nothing — they read the value in one command. Real protection here is a tightly scoped Role/RoleBinding that limits which identities can read Secret objects in a given namespace at all, following the same least-privilege instinct you've already seen applied to Linux service accounts back in Week 2.
2. **Encryption at rest for `etcd`.** Kubernetes stores every object, Secrets included, in `etcd`. By default, many cluster distributions store that data on disk *unencrypted* — meaning anyone with filesystem access to an `etcd` node (a stolen disk, a misconfigured backup, a compromised node) can read Secret values directly out of the datastore, base64 decode trivial in hand. Kubernetes supports an `EncryptionConfiguration` for the API server that encrypts Secret data before it's written to `etcd` — but it is an opt-in cluster configuration, not a default, and plenty of real clusters running in the wild don't have it turned on.

Put those together and the honest statement is: **using a Kubernetes Secret object instead of a ConfigMap is good practice and better than nothing** — it keeps sensitive values out of your Pod spec's plain-text `env` block, out of your Deployment YAML committed to Git, and gives you a single object to apply RBAC restrictions against — **but it is not, by itself, "encrypting your credential."** A learner who walks away from this chapter thinking "I used a Secret, so my database password is secure" has absorbed exactly the wrong lesson. A Secret is a *container with a label on it saying "sensitive, handle carefully"* — the actual protection comes from who's allowed to open that container and whether the shelf it sits on is itself locked.

### Where real production practice goes from here

Given all of that, you'd be reasonable to ask: if a raw Kubernetes Secret isn't real protection on its own, what do production systems actually do? The short, honest answer, without getting ahead of Week 11's full treatment: most production systems don't rely on raw Kubernetes Secrets as the source of truth for genuinely sensitive credentials at all. Instead, they run an external **secrets manager** — a purpose-built vault-style system (HashiCorp Vault, AWS Secrets Manager, Google Secret Manager, Azure Key Vault, and similar) that stores the actual credential, encrypted at rest with dedicated key-management infrastructure, with fine-grained access policies, audit logging of every read, and — critically — automatic **rotation**, so a leaked credential has a limited lifetime instead of being valid forever. The credential gets synced into the cluster at deploy time — either injected into a Kubernetes Secret object just before the Pod starts (via a sidecar or an admission-time injector), or fetched directly by the application at startup using a short-lived, workload-scoped identity — so a Kubernetes Secret, if one exists at all, becomes a thin, ephemeral pass-through rather than the actual system of record. Week 11 ("Secrets Management") goes deep on exactly how that integration works and the specific failure modes of each approach; the seed to plant here is just that this chapter's Secret object is a real, useful building block, and also honestly not the end of the story for anything that actually matters.

---

## Part 4: A Worked Example — Wiring Both Into One App

Time to put ConfigMap and Secret together against one concrete, small app: `invoice-api`, which needs a non-sensitive log level, a non-sensitive feature flag, and a sensitive database password, all delivered into the same running container.

**The ConfigMap** (non-sensitive settings, consumed as environment variables):

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: invoice-api-config
data:
  LOG_LEVEL: "info"
  FEATURE_NEW_PRICING: "true"
```

**The Secret** (the sensitive database password):

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: invoice-api-db-secret
type: Opaque
data:
  DB_PASSWORD: c3VwZXJzZWNyZXRwYXNzMTIz
```

**The Deployment**, wiring both into the container:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: invoice-api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: invoice-api
  template:
    metadata:
      labels:
        app: invoice-api
    spec:
      containers:
      - name: invoice-api
        image: registry.example.com/invoice-api:1.4.2
        envFrom:
        - configMapRef:
            name: invoice-api-config
        env:
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: invoice-api-db-secret
              key: DB_PASSWORD
        ports:
        - containerPort: 8080
```

Trace exactly what happens when this Deployment is applied and a Pod starts:

1. The kubelet on the chosen node asks the API server for the full Pod spec, which includes the `envFrom` and `env` blocks above referencing the ConfigMap and Secret by name.
2. Before starting the container, the kubelet resolves both references: it reads `invoice-api-config` from the API server and expands every key in its `data` map into an environment variable — so the container's process gets `LOG_LEVEL=info` and `FEATURE_NEW_PRICING=true` automatically, no matter what other keys might later be added to the ConfigMap.
3. For the Secret, the kubelet reads `invoice-api-db-secret`, takes the value under the `DB_PASSWORD` key, **base64-decodes it** (this decode is one of the few places Kubernetes does it for you automatically — the app never has to decode anything itself), and sets the container's `DB_PASSWORD` environment variable to the *decoded* plaintext, `supersecretpass123`.
4. The application, inside the container, does nothing special at all — it just reads `os.environ["DB_PASSWORD"]` (or whatever your runtime's equivalent is) and gets the real plaintext password, exactly as if it had been set by hand. From the application's point of view, `LOG_LEVEL`, `FEATURE_NEW_PRICING`, and `DB_PASSWORD` are indistinguishable — three ordinary environment variables. The distinction between "came from a ConfigMap" and "came from a Secret" is entirely a cluster-side, API-level and storage-level distinction; it has already been erased by the time your code touches it.

That last point is worth sitting with: **the ConfigMap/Secret distinction protects the value on its way into the container — via RBAC on who can read the source object, and (if configured) encryption at rest in `etcd` — not once it's inside the running process.** Once `DB_PASSWORD` is a plaintext environment variable inside a live container, anyone who can exec into that container, or read `/proc/<pid>/environ` with sufficient privilege, or trigger the app to accidentally log its own environment, can see it in plaintext — same as any other environment variable. That's not a flaw specific to Kubernetes Secrets; it's just the honest boundary of what "keeping configuration out of the image" can protect against versus what it can't.

---

## Points to Remember

- **Configuration doesn't belong baked into a container image** — the same image should run unchanged across dev/staging/prod, with only its injected configuration differing; rebuilding an image just to change a config value defeats Week 4's build-once-deploy-many discipline.
- **A ConfigMap is a Kubernetes object holding non-sensitive key-value configuration**, consumed by a Pod either as environment variables (`envFrom`/`env` — simple, but frozen at container start) or mounted as files in a volume (can update live without a Pod restart, but only helps if the application actually re-reads or watches the file).
- **A Secret is base64-*encoded*, not encrypted, by default** — base64 is a trivially reversible encoding, not a cipher; a Secret object alone is not a real security control unless it's paired with RBAC restricting who can read Secret objects and, ideally, encryption at rest configured for `etcd`.
- **Production systems typically layer an external secrets manager** (Vault, AWS/GCP/Azure equivalents) in front of raw Kubernetes Secrets, syncing credentials in at deploy time with rotation and audit logging that a bare Secret object doesn't provide on its own — Week 11 covers this in full depth.
- **Once a value lands inside a running container as an environment variable, the ConfigMap/Secret distinction has already done its job** (or hasn't) — the kubelet resolves and (for Secrets) base64-decodes both before the container starts, and from the application's own code, a value that came from a ConfigMap and one that came from a Secret are indistinguishable.
- **The Core/Pro framing applies here too:** knowing to put non-sensitive config in a ConfigMap and sensitive config in a Secret, wired into a Pod spec correctly, is Core-path fluency; deciding whether raw Secrets are good enough for an organization's actual threat model — or whether an external secrets manager needs to sit in front of them — is the Pro-path, architect-owned extension.

---

## Quick Check: Fill in the Blanks

1. Rebuilding a container image just to change a configuration value defeats the __________ (two words) discipline established in Week 4.
2. A ConfigMap can be consumed by a Pod either as environment variables or mounted as __________ in a volume.
3. Environment variables sourced from a ConfigMap are fixed at container __________ and won't update on a live Pod without a restart.
4. A Kubernetes Secret's values are __________, not encrypted, by default — a trivially reversible transformation, not a cipher.
5. Real protection for a Secret's contents depends on RBAC and, ideally, __________ at rest configured for etcd.

**Answers:** 1. build-once-deploy-many — 2. files — 3. start (or "startup") — 4. base64-encoded (or "encoded") — 5. encryption

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-05/session-5.3-quiz.md`](../../assessments/quizzes/week-05/session-5.3-quiz.md) · Answer key: [`assessments/answer-keys/week-05/session-5.3-quiz-answers.md`](../../assessments/answer-keys/week-05/session-5.3-quiz-answers.md)

Interview-style questions for this topic:

1. *"Is a Kubernetes Secret encrypted? Walk me through exactly what protection it does and doesn't provide by default."*
2. *"When would you choose to mount a ConfigMap as a volume instead of consuming it as environment variables?"*
3. *"A Pod is stuck in `CreateContainerConfigError`. What's your diagnostic process?"*
4. *"Why doesn't a raw Kubernetes Secret satisfy a real production secrets-management requirement on its own?"*
5. *"Design the configuration strategy for an app that needs different config values in dev, staging, and prod, using the same Deployment YAML in all three."*

---

## Core path — guided activity

**Fix the Miswired Secret.** You'll be given a ConfigMap, a Secret, and a Deployment manifest for a small app where a key name doesn't line up between what's defined and what's referenced — find the mismatch using the same `kubectl describe pod` diagnostic process this chapter described, and fix it. Full instructions: [`codebase/exercises/week-05/session-5.3/`](../../codebase/exercises/week-05/session-5.3/).

## Pro path — extended challenge

Design the configuration strategy for an app that needs genuinely different config values per environment (dev/staging/prod) while keeping the *same* base Deployment YAML across all three — reasoning about how ConfigMaps and Secrets should be named, namespaced, and layered so only the config *source* changes per environment, never the Deployment manifest itself.

## What's next

Session 5.4 — **Scheduling AI Workloads** — covers resource requests/limits and the basics of GPU resource scheduling, building directly on the Pod spec vocabulary this session and 5.2 established.
