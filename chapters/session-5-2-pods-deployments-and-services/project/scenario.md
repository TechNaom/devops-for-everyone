# Project Scenario: Two Versions, One Service

**Session 5.2 Project — Pro path**

## The situation

`checkout-api` is a small internal service. The team wants to run **two versions simultaneously** for a short window: `v1` (the current, stable version, still handling the overwhelming majority of traffic) and `v2` (a new version the team wants a small slice of real traffic to exercise before rolling it out fully). Both versions need to sit behind **one single, stable address** — nothing calling `checkout-api` should have to know there are two versions running, or change anything about how it connects.

This is deliberately a *setup* for the real thing: Week 8 covers canary rollout strategy, traffic-shifting percentages, and automated promotion/rollback in full depth. This project is not that — it's the object-model mechanics underneath all of it: how do you get two independently-versioned, independently-scaled sets of Pods to sit behind the same Service at the same time, using nothing but labels? If you can't answer that question precisely, none of Week 8's tooling will make sense as anything but magic.

## What you're given

- Two Deployments already exist, `checkout-api-v1` and `checkout-api-v2` (see the `image:` tag in each — that's the only functional difference between them).
- `checkout-api-v1` runs 9 replicas. `checkout-api-v2` runs 1 replica. (Do the arithmetic on what that ratio implies about the traffic split, once both are behind one Service with even load-balancing — that's part of the exercise.)
- One Service needs to front both Deployments at once.

## What to design

1. **The label scheme.** Both Deployments' Pod templates need a label that's *shared* (so one Service selector can match Pods from both) and a label that's *distinct* (so you can still tell a `v1` Pod from a `v2` Pod with `kubectl get pods --show-labels`, and so a future, more surgical Service could target just one version if needed).
2. **The Service.** Write the single Service manifest that selects Pods from *both* Deployments by targeting only the shared label — not the version-specific one.
3. **A written explanation** (a few sentences is enough) of:
   - Exactly why the Service's selector must use the shared label and *not* the version-specific one, for both versions to receive traffic.
   - What the 9:1 replica ratio actually does to the traffic split, given that a Service load-balances roughly evenly across whatever Endpoints currently match its selector (hint: this is *not* the same mechanism Week 8's dedicated canary tooling uses, and it's worth being explicit about why a replica-ratio "canary" is a blunt instrument compared to real traffic-percentage control).
   - What would have to change in this manifest if the team later decided they specifically wanted to send requests to *only* `v2` for a debugging session, temporarily.

## Files

- `deployment-v1.yaml` / `deployment-v2.yaml` — the two versions (already correctly labeled — study them, don't just skim).
- `service-template.yaml` — a Service manifest with a `TODO` where the selector needs to be filled in.
- `solution.md` — the completed manifests plus the full written reasoning, once you've made a genuine attempt.

> As with the Core exercise, there's no live cluster wired up here — reason through the manifests and the label-matching logic by hand; that's the actual skill being tested.
