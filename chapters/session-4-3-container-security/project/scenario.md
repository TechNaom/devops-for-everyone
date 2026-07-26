# Project Scenario: The Pre-Production Image Review

You're the architect on call for image promotions this week. Any team that
wants their image promoted from staging into the production registry has to
get it past your team's **container security checklist** first — not a
vague "looks fine to me," but a real, written checklist that names exactly
what's being checked and why, so any reviewer (not just you) can apply it
consistently and any team being reviewed knows exactly what's expected
before they even ask.

Today, the `notifications` team wants `notification-worker` promoted. It's
a small Node.js service that polls a queue and sends outbound notification
emails. It builds. It runs. Nobody on that team has looked at it through a
security lens before asking for promotion.

## Your two deliverables

1. **The checklist itself** — `checklist-template.md` in this directory is
   a scaffold with the four required categories from this session's lesson
   (non-root, minimal base image, scanning, no baked-in secrets) plus a fifth
   category for supply-chain basics. Fill in, for each category, what you'd
   actually check and what a pass/fail looks like — specific enough that a
   different reviewer could apply it the same way you would.
2. **Applying it** — review `notification-worker.Dockerfile` (also in this
   directory) against your completed checklist. For every category, state
   explicitly: does this image pass, fail, or pass-with-a-follow-up? If it
   fails, say exactly what the fix is, the same level of specificity as the
   Core exercise's fixes.

This Dockerfile has **more than four issues** — deliberately more than the
Core exercise's Dockerfile, and at least one issue that doesn't map cleanly
onto the Core exercise's four categories at all. Finding that one is most of
the point of this project: a real checklist has to be general enough to
catch problems you didn't specifically anticipate, not just a lookup table
for the four bugs you've already seen once.

## What makes this the Pro-path version

The Core exercise hands you a Dockerfile with a known, fixed set of bugs and
asks you to fix them. This project asks you to build the *tool* a real team
would use to catch this class of problem repeatedly, across every image,
without an architect having to personally eyeball each one — and then prove
the tool actually works by using it on a Dockerfile you haven't seen fixed
anywhere in this course yet. That's the actual difference between "I fixed
this one bug" and "I built something that would have caught it, and the
next one like it, automatically."

Compare your completed checklist and review against `solution.md` once
you've made a genuine attempt — it includes a full reference checklist and
a fully worked review, not just a list of what's wrong.
