# Branching Strategy

This document exists so a new contributor never has to ask five people the same question
about how this repo works. Read it once, before your first pull request.

## We use trunk-based development

There is one long-lived branch: `main`. It is always in a releasable state — every commit on
`main` has already passed CI and been reviewed. We do not maintain a long-lived `develop`,
`staging`, or `release` branch; environment promotion happens through deployment tooling, not
through parallel long-lived Git branches. See Session 1.3 for why this is the default instead
of GitFlow-style long-lived branches: the longer a branch lives before merging, the more
expensive and riskier its eventual merge becomes, and the less true "main is releasable" is
at any given moment.

## Branch naming

Branch off `main` using: `<type>/<short-description>`, for example `fix/checkout-null-total`
or `feat/add-retry-to-payment-client`. Common `<type>` values: `feat`, `fix`, `chore`, `docs`.
Branches should live for **one to two working days** at most. If a branch is still open after
that, that's usually a sign the change should have been split smaller, not a sign you need
more time.

## Main branch protection (exactly as configured)

- Requires **1** approving review before merge.
- Requires the **`Lint and test`** status check to pass.
- Force-pushes to `main`: **disallowed**.
- Direct pushes to `main`: **disallowed**, including for repository administrators.
- No "break-glass" exemption exists. A genuine production emergency still goes through an
  expedited pull request with one reviewer pulled in immediately — it does not bypass review
  or CI. Any time this expedited path is used, it's logged and discussed in the next
  postmortem as a systemic event worth understanding, not a routine escape hatch.

## Day-to-day workflow

1. Branch off the latest `main`.
2. Commit early and often; open the pull request as soon as there's something to look at,
   even if it's still a draft — don't wait until the branch is "done" to let CI and reviewers
   see it.
3. Wait for the required `Lint and test` check to run and go green, and for at least one
   approving review.
4. If CI fails, fix it on the same branch — don't merge around it, and don't ask for the
   check to be skipped.
5. Once approved and green, squash-merge (keeps `main`'s history one commit per logical
   change) and delete the branch.

## If something breaks after merging

Open `.github/POSTMORTEM_TEMPLATE.md`, copy it into a new file under
`docs/postmortems/<date>-<short-title>.md`, fill it in, and open it as a pull request like
any other change. See `postmortem-example-filled.md` in this solutions folder for what a
completed one looks like end to end.
