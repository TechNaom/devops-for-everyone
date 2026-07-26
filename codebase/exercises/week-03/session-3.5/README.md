# Exercise: Fix the Reusable Workflow Wiring

**Session:** 3.5 — Pipeline-as-Code
**Format:** Reading and editing two YAML files — ~25–35 minutes
**Files provided here:** `reusable-build.yml`, `caller-ci.yml`

---

## The setup

You've been handed two workflow files from a real-looking (but broken) setup:

- `reusable-build.yml` — meant to be the shared "lint → test → build → deploy" pipeline shape, callable from any application repo. In a real repository this file would live at `.github/workflows/reusable-build.yml` in a shared platform repo.
- `caller-ci.yml` — meant to be the CI entry point in an application repo, invoking the shared pipeline above. In a real repository this file would live at `.github/workflows/ci.yml` in the application repo.

Someone wired these up quickly, and the pipeline doesn't work: a run against the calling workflow fails before the `deploy` job ever executes anything.

## The task

Find and fix **both** bugs so that `caller-ci.yml` successfully invokes `reusable-build.yml`, with the right inputs reaching the right places.

### Task 1 — Read the reusable workflow's `deploy` job carefully

Look at what `deploy` in `reusable-build.yml` actually references: `environment: ${{ inputs.environment }}` and `--env ${{ inputs.environment }}` in its `run:` command. Now look at the `on: workflow_call: inputs:` block at the top of the same file. Is `environment` declared there at all? A caller cannot pass an input a reusable workflow hasn't declared — GitHub Actions will fail the run rather than silently ignore the extra value.

### Task 2 — Check whether the caller actually supplies what the callee needs

Even after you fix Task 1, look at `caller-ci.yml`'s `with:` block. It passes `node-version`, but does it pass `environment`? Declaring an input on the callee side is necessary but not sufficient — the caller has to actually supply a value for every input the callee marks `required: true`, or that run fails too.

### Task 3 — Confirm the secret wiring is already correct

`reusable-build.yml` declares `deploy-token` as a required secret. Check that `caller-ci.yml`'s `secrets:` block actually supplies it, and notice that the name on the left (`deploy-token`, matching the callee's declared secret name) doesn't have to match the name on the right (`${{ secrets.DEPLOY_TOKEN }}`, the caller's own repository secret) — this part of the wiring in the starter file is already correct. Understanding *why* it's correct is part of the exercise: it's worth being able to explain what would happen if this block were missing entirely (see this session's quiz, question 6).

## What "done" looks like

- `reusable-build.yml`'s `on: workflow_call: inputs:` block declares an `environment` input (`required: true`, `type: string`), matching what the `deploy` job actually references.
- `caller-ci.yml`'s `with:` block passes a value for `environment` (e.g., `production`) in addition to `node-version`.
- Both files remain valid YAML, and the `uses:` and `secrets:` wiring between them is internally consistent — the callee declares exactly what the caller supplies, nothing more, nothing less.

## Checking your work

There's no CI runner available in this exercise format to actually execute these files. Once you've made your fix, compare against the corrected pair in [`codebase/solutions/week-03/session-3.5/`](../../../solutions/week-03/session-3.5/). Your formatting may differ slightly, but the `environment` input must be declared on the callee with `required: true`, and the caller must supply a matching value under `with:`.

A simple way to self-check the fix's reasoning, even without running it: for every input and secret an `on: workflow_call:` block declares as `required: true`, find the matching key under the caller's `with:` (for inputs) or `secrets:` (for secrets) block. If any required item has no matching entry on the caller's side, the wiring is still broken.

## Pro path

See this session's Pro-path project: design a single reusable workflow shared across three hypothetical repos with slightly different needs — one requiring an extra deployment-approval step the other two don't — using `workflow_call` inputs to parameterize the difference instead of forking the workflow three ways.
