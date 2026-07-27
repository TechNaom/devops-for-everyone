# Solution: One Deployment, Three Environments

## The core design decision

The Deployment manifest never mentions dev, staging, or prod anywhere in
its spec — it references a ConfigMap and a Secret by **fixed, stable
names** (`invoice-api-config`, `invoice-api-db-secret`). What varies between
environments is never the Deployment file; it's the *content* deployed
under those same names, in each environment's own namespace.

```yaml
# invoice-api-deployment.yaml -- byte-for-byte identical in dev, staging, prod
apiVersion: apps/v1
kind: Deployment
metadata:
  name: invoice-api
  # no namespace: field here -- see TODO 1 answer below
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

## TODO 1 — namespace

Leave `namespace:` out of the Deployment manifest itself. Instead, each
environment gets its own Kubernetes **namespace** (`invoice-dev`,
`invoice-staging`, `invoice-prod`), and the namespace is supplied at apply
time (`kubectl apply -f invoice-api-deployment.yaml -n invoice-staging`, or
via a Kustomize overlay's own namespace setting — see below), not hardcoded
into the file. This is what actually lets the *same* file be applied three
times, once per environment, without editing it: the environment is a
property of *where* you apply the file, not *what* the file says.

## TODO 2 — ConfigMap content per environment

Each environment gets its own `invoice-api-config` ConfigMap — same name,
different `data` values — deployed into that environment's namespace:

```yaml
# dev/configmap.yaml (namespace: invoice-dev)
apiVersion: v1
kind: ConfigMap
metadata:
  name: invoice-api-config
  namespace: invoice-dev
data:
  DB_HOST: "dev-db.internal"
  LOG_LEVEL: "debug"
  FEATURE_NEW_PRICING: "true"
---
# staging/configmap.yaml (namespace: invoice-staging)
apiVersion: v1
kind: ConfigMap
metadata:
  name: invoice-api-config
  namespace: invoice-staging
data:
  DB_HOST: "staging-db.internal"
  LOG_LEVEL: "info"
  FEATURE_NEW_PRICING: "true"
---
# prod/configmap.yaml (namespace: invoice-prod)
apiVersion: v1
kind: ConfigMap
metadata:
  name: invoice-api-config
  namespace: invoice-prod
data:
  DB_HOST: "prod-db.internal"
  LOG_LEVEL: "warn"
  FEATURE_NEW_PRICING: "false"
```

Because Kubernetes namespaces are their own isolated scope for object names,
three ConfigMaps can all be named `invoice-api-config` and coexist without
conflict, each providing different content to whichever copy of the
Deployment is running in that same namespace. The Deployment's
`configMapRef: { name: invoice-api-config }` resolves to "the ConfigMap
named `invoice-api-config` *in this Pod's own namespace*" — it's implicitly
scoped, which is exactly the mechanism that makes "same file, different
data" work without a single template variable.

A team with more than a handful of environment-specific values, or that
wants explicit, auditable diffs between environments, would reach for
**Kustomize**: one `base/` directory holding the shared Deployment, and a
`overlays/dev/`, `overlays/staging/`, `overlays/prod/` directory each holding
just that environment's ConfigMap/Secret plus a `kustomization.yaml`
declaring the target namespace — `kubectl apply -k overlays/prod/` then
applies the shared base combined with that overlay's environment-specific
resources. The reasoning is identical to the plain-namespace approach above;
Kustomize just gives you a standard, tool-supported way to organize it
instead of hand-rolling directory conventions.

## TODO 3 — should prod's Secret be handled differently?

Yes, and this is the point in the exercise that ties directly back to this
chapter's honest warning about base64 not being encryption. Applying dev's
`invoice-api-db-secret` the same way as prod's — a plain YAML file with a
base64-encoded value, checked into the same manifests repo, applied with
`kubectl apply -f` — is a reasonable, low-stakes choice for a
throwaway dev credential that grants access to nothing anyone cares about.
It is **not** an acceptable way to handle a real production database
password, for exactly the reason Part 3 of the lesson explained: a base64
value sitting in a Git-committed YAML file is only one `base64 -d` away
from anyone with read access to that repository, permanently, until the
credential is rotated (and Git history means "deleting the file later"
doesn't actually remove it from history).

The production-appropriate handling: prod's `DB_PASSWORD` should not be
hand-authored base64 in a manifest at all. It should live in an external
secrets manager (this session's lesson names HashiCorp Vault and the major
cloud providers' equivalents, and Week 11 covers the integration in depth),
and get synced into the cluster's `invoice-api-db-secret` object at deploy
time — either by a controller/operator that watches the vault and
materializes a Kubernetes Secret automatically, or by the application
fetching the credential directly at startup using a workload identity,
bypassing a Kubernetes Secret object for that value entirely. Either way,
the *Deployment* manifest above still doesn't change — it still just says
`secretKeyRef: { name: invoice-api-db-secret, key: DB_PASSWORD }` — but the
*source of truth* for what's behind that name, in prod specifically, is no
longer "a YAML file a person wrote and committed."

## Why this matters

The whole exercise is really testing one idea: **the Deployment YAML is not
where environment differences should live, ever** — not as hardcoded
values, not as commented-out alternatives, not as a "smart" entrypoint
script picking a branch at runtime. The moment the Deployment file itself
starts differing between environments, you've lost the guarantee that what
you tested in staging is structurally the same thing running in prod. Every
environment difference belongs in the *data* behind a fixed reference name
— ConfigMap and Secret content, scoped by namespace or overlay — never in
the manifest that consumes it.
