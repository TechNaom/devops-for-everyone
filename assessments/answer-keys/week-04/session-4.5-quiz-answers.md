# Session 4.5 Quiz Answers: Container Registries

---

**1. Answer: B.**
`latest` is Docker's default tag, and nothing about it is inherently "the
newest" or "the most tested" — it's a mutable pointer that any push can
silently repoint at a different image. Because of that, "we deployed
`latest`" doesn't tell you, days or weeks later, which actual build is
running — you can't reproduce it, and you can't confirm two hosts pulling
`latest` at different times are even running the same bytes.

---

**2. Model answer.**
A **tag** (e.g. `myapp:1.4.2`) is a human-assigned, mutable label — pushing
a new image under an existing tag simply repoints it, and the registry
doesn't retain built-in history of what it used to point to. A **digest**
(`sha256:...`) is a content hash of the image itself — it can never be
repointed, because it *is* the content, not a label attached to it. Only the
digest reliably answers "exactly which image is running," because a tag can
have changed meaning since the last time anyone looked at it; a digest
cannot. In practice, the fix is either using immutable tags (a registry
setting that rejects re-pushing an existing tag) or checking the running
container's actual digest directly (`docker inspect --format='{{.Id}}'`)
rather than trusting the tag name alone.

---

**3. Model answer.**
It's not impossible because a container build is not guaranteed to be
bit-for-bit reproducible even from the identical commit: a base image tag
can resolve to a different digest between the two builds, an unpinned
package manager dependency can resolve to a newly released patch version,
and build-time state can otherwise differ subtly. Two "same commit" builds,
run at two different times, can produce two different images with two
different digests — so staging can genuinely have tested different bytes
than what's running in production, even though both came from the same git
commit. The fix is image promotion: build the image exactly once after CI
passes, tag it (e.g. with the commit SHA), and promote that *same* digest
forward to staging and then production by re-tagging or copying it between
registry namespaces — never rebuilding at any later stage. That guarantees
the digest running in production is byte-for-byte identical to what staging
actually tested.

---

**4. Model answer.**
Every build (e.g. every merge to `main`) gets automatically tagged with its
git commit SHA (`myapp:a3f9c1d`) — cheap, unique, and traceable straight
back to the exact diff via `git show`. Separately, when a team decides a
specific commit constitutes an official release, that same image (promoted,
not rebuilt) gets an additional semantic-version tag (`myapp:2.9.0`) for
human-facing communication (changelogs, release notes). `latest` can still
exist as a convenience pointer for local development, but production deploy
pipelines are never configured to pull it — they pull a specific SHA or
version tag (or, most defensively, a specific digest).

---

**5. Model answer.**
A workable tiered policy: semantic-version release tags are kept
indefinitely — they're few in number, high in value for rollback and audit,
and cheap to retain forever. SHA-tagged images from ordinary commits are
kept in full for a limited recent window (e.g. the last 30 days), covering
active debugging and same-sprint rollback needs; after that window, only
the most recent N (e.g. 10) SHA tags per branch are retained, and older
ones are deleted, since nobody realistically rolls back to a four-month-old
feature-branch commit. Untagged/dangling layers (no tag references them at
all) get deleted quickly (e.g. after 7 days), since nothing can be pulled by
name once it's untagged, so there's no debugging value in keeping them
around. The governing idea: retention is asymmetric, tiered by how likely an
image class actually is to be needed again, not one blanket rule for
everything in the registry.

---

**6. Model answer** (any two of):
Control over what images are available across the organization (only
vetted, scanned images get used, instead of every team independently
pulling whatever public image looked convenient); integrated vulnerability
scanning on every push, blocking known-CVE images before they're ever
deployable; insulation from Docker Hub's pull-rate limits, which are a real
and well-documented failure mode for CI pipelines and large clusters pulling
the same public image simultaneously; and keeping proprietary, compiled
application code off the public internet by default, with access control
tied to the organization's own identity system.
