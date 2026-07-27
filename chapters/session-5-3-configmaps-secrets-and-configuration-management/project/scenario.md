# Project Scenario: One Deployment, Three Environments

`invoice-api` currently has three separate, hand-maintained copies of its
Deployment YAML — one committed for dev, one for staging, one for prod —
because each environment needs a different database hostname, a different
log level, and a different value for the `FEATURE_NEW_PRICING` flag. The
`DB_PASSWORD` naturally differs too, and per this session's lesson, it's
sourced from a Secret, not a ConfigMap.

Having three near-duplicate Deployment YAMLs is exactly the kind of drift
risk this program keeps warning about: someone bumps the image tag in the
prod copy during an incident, forgets to backport that change to the
staging copy, and three weeks later staging is testing against a stale
image nobody meant to leave there. The three files were never actually the
same manifest being promoted through environments — they're three
independently-drifting artifacts that happen to look similar.

## What actually varies between dev, staging, and prod

| Value | dev | staging | prod |
|---|---|---|---|
| `DB_HOST` | `dev-db.internal` | `staging-db.internal` | `prod-db.internal` |
| `LOG_LEVEL` | `debug` | `info` | `warn` |
| `FEATURE_NEW_PRICING` | `true` | `true` | `false` |
| `DB_PASSWORD` | (a dev credential) | (a staging credential) | (a real, sensitive prod credential) |

## What must NOT vary

The image (`registry.example.com/invoice-api:1.4.2`), the container port,
the replica count logic, and the resource shape of the Pod spec itself —
everything that isn't actually environment-specific configuration. If any
of those differ between environments' actual running manifests, you've lost
the thing build-once-deploy-many is supposed to guarantee: that what you
tested is what's running.

## Your task

Design a configuration strategy where **one Deployment manifest** —
unchanged, byte-for-byte, across all three environments — references a
ConfigMap and a Secret by a fixed name, and only the *content* behind those
names changes per environment. Fill in the three `TODO` sections in
`manifests-template/` and justify, in writing, exactly how each environment
would end up with different values reaching the same container spec.

Specifically, design and justify:

1. **How the same Deployment YAML avoids hardcoding anything environment-specific** — what does it reference by name, and what does it deliberately NOT know about which environment it's running in.
2. **How the ConfigMap/Secret content differs per environment** without duplicating the Deployment file itself — namespace-per-environment, separate manifest files per environment applied alongside the shared Deployment, or a templating/overlay tool (Kustomize is the natural fit and worth naming specifically, even if you don't hand-write full overlay syntax).
3. **What changes about how the Secret's prod value is created and stored**, given this chapter's honest point that a raw Secret's base64 encoding is not real protection — does prod's `DB_PASSWORD` deserve different handling than dev's, and if so, what and why?
