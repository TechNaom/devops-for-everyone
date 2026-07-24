# Session 1.6 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Branch protection rules absolutely do block direct pushes when correctly configured and correctly matched to a real, existing status check — this is the entire premise of trunk-based development being safe at scale. The far more common real-world failure is a mismatch: the required check name in the protection rule doesn't exactly match the job name GitHub Actions (or GitLab CI) actually reports, so the platform treats the check as "not required" or "not yet seen," and the merge/push path opens up. A, C, and D are all false claims about how these platforms behave — if a learner picks one of those, it's worth confirming they understand protection rules are real, enforced guarantees, not conventions, and that the actual failure mode is almost always a configuration mismatch.

---

**2. Grading guidance**

A strong answer explains that most platforms (GitHub included) will only let you select a status check as "required" in the branch protection settings if that check has already run at least once against the repository — the platform needs a record that the check exists before it can be required. If you try to configure "require the Lint and test check" before that workflow has ever executed, the check won't appear as a selectable option, or the setting won't have any real effect. The fix is the order given in the chapter: push the workflow file once (the one intentional exception to "no direct pushes to main," since protection doesn't exist yet at that point), confirm it runs successfully, and only then turn on protection and select it as required.

Partial credit if the answer identifies "the check needs to exist first" without explaining the ordering implication for when protection can safely be turned on.

---

**3. Answer: C**

Option C is specific enough that answering it honestly requires real diagnostic work — naming an actual signal, at an actual stage, for an actual one of the Three Ways. Options A, B, and D are exactly the kind of vague headers this session warns against: they can be answered with a single generic sentence regardless of what actually happened, which is precisely why they produce postmortems nobody learns anything from. D also reintroduces blame, which Session 1.5 covers as actively counterproductive.

---

**4. Grading guidance**

A strong answer identifies that an admin exemption for "emergencies" undermines the entire premise of trunk-based development: the guarantee that `main` is always releasable and reviewed. In practice, "emergency" exemptions get used far more often than genuine emergencies justify, quietly normalize working around review, and remove the exact safety net that makes trunk-based development trustworthy in the first place — the same First Way tension between local convenience and whole-system safety from Session 1.1. It should also connect to Session 1.5's blameless framing: an exemption "for emergencies" that gets used under pressure and goes wrong is a predictable systemic gap, not an individual failure, and the postmortem process should treat repeated exemption usage as a signal that the process itself needs fixing.

A strong safer alternative names something concrete: a documented, rare "break-glass" procedure that still goes through an expedited PR and review (even a single fast reviewer) rather than bypassing review and CI entirely, with every use of that procedure automatically logged and reviewed in the next postmortem/retro as a systemic event worth understanding. Partial credit if the answer identifies the risk clearly but doesn't propose a concrete alternative beyond "don't allow exemptions."

---

**5. Grading guidance**

The listed document fails because it names the practice ("trunk-based development") without operationalizing it for someone who has never worked on this specific repo. A strong answer identifies several concrete gaps: it doesn't say what branch naming convention to use, how short "short-lived" actually is in days, what the exact protection rules are (number of required reviews, the required check's name, whether force-pushes are disallowed), what to do if the required CI check fails on your PR, or the actual day-to-day sequence (branch, commit, open PR early, wait for check and review, merge, delete branch). "Please follow best practices" is the tell — it assumes the reader already knows what this team's best practices specifically are, which defeats the entire purpose of writing the document.

Full credit requires naming at least three of these concrete gaps, not just asserting the document is "too vague."

---

**6. Grading guidance**

This is a direct application of Part 3's "done well vs. done technically" framing. The learner has assembled all four required artifacts, but hasn't verified any of them actually work under real conditions — this is "done technically" by the chapter's own definition. A strong answer specifies exactly what verification looks like: clone the repo, attempt a direct `git push origin main` and confirm it's rejected with a real error; then make the same change on a branch, open an actual pull request, watch the required CI check run and report status, and confirm the merge option stays disabled until both the review and the check are satisfied. Without this step, the learner has configuration they're hoping is correct, not configuration they know is correct — and a typo in a required check's name (see Question 1) would go completely unnoticed.

Partial credit if the answer identifies "they should test it" without naming the specific verification actions (direct push attempt and a real PR walkthrough).
