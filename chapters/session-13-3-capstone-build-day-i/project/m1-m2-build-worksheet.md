# M1/M2 Build Worksheet

Fill in every `___FILL_ME___` below with your own build's actual details
(not a hypothetical — describe what you actually built, or plan to).
Compare against `m1-m2-build-solution.md` (corvus-desk's own build,
described in full) once you've made a genuine attempt.

## Part 1 — The four M1 artifacts

1. **Dockerfile**: what base image, and is it multi-stage with a non-root
   user? Paste the key lines or describe the structure: ___FILL_ME___
2. **IaC (Terraform or equivalent)**: what does it actually provision
   (cluster, node pool, networking), and does it apply cost-attribution
   tags at provisioning time: ___FILL_ME___
3. **Kubernetes manifests**: what objects (Deployment, Service, HPA) and
   what does the HPA scale on (tie this back to Session 13.2's autoscaling
   policy decision): ___FILL_ME___
4. **GitOps configuration**: what tool (ArgoCD, Flux, or equivalent), and
   is self-healing/automated sync actually enabled: ___FILL_ME___

## Part 2 — M1's acceptance bar, actually run

1. **Retrieval recall@5 on your golden set**: what number did you
   actually get, and what's your golden set's query count: ___FILL_ME___
2. **The reproducibility test**: did you actually run "delete everything,
   rebuild from a clean state"? What happened: ___FILL_ME___

## Part 3 — M2's tool-use layer

1. **What tool(s) does your assistant call**, and where specifically does
   the allowlist enforcement happen (be specific — file/function, not
   "in the backend somewhere"): ___FILL_ME___
2. **Prove the enforcement holds**: describe a scenario prompt you tested
   that tried to induce an out-of-allowlist call, and what actually
   happened: ___FILL_ME___

## Part 4 — Where this build differs from the reference build, and why

1. **Name at least one place your build made a different choice** than
   this chapter's reference build (a different base image, a different
   HPA metric, a different tool-gateway pattern), and defend it:
   ___FILL_ME___
2. **What would you do differently if you rebuilt this milestone from
   scratch**, now that you've actually done it once: ___FILL_ME___
