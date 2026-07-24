# Session 1.2 Quiz — Answer Key

---

**1.** **B** — Commit → Build → Test → Package → Deploy → Operate → Feedback.
Testing has to follow a build (you test the thing that got built), and
packaging into a versioned, deployable artifact happens after tests pass but
before deployment.

---

**2.** A strong answer covers: the lifecycle is a loop because the
**Feedback** stage routes signals generated while operating the software
(incidents, performance data, support tickets, usage patterns) back to the
people deciding what to build next — closing the circle back to Commit. A
team that treats it as a line automates the forward path (commit through
operate) but leaves the feedback path manual, slow, or nonexistent — they
notice problems in production but have no reliable, fast mechanism turning
those observations into the next fix. The practical cost: the same class of
incident recurs because nothing routed the lesson back into what gets built.

---

**3.** Any two of:
- Automated tests run at commit time, as part of the same pipeline that
  builds the code, rather than starting only after development is "done."
- Developers write and maintain tests for their own code, rather than
  handing that responsibility entirely to a separate QA team.
- A broken test fails the build within minutes, while the change is still
  fresh in the author's head, instead of surfacing days or weeks later when
  context has gone cold.
- The expensive, hard-to-automate checks (exploratory/manual testing) get
  reserved for what automation genuinely can't catch, rather than being the
  only check that exists.

---

**4.** **B** — Change failure rate. (The four DORA metrics are: deployment
frequency, lead time for changes, change failure rate, and time to restore
service. Code coverage, story points, and time between commits are not DORA
metrics.)

---

**5.** This scenario describes high **deployment frequency** paired with a
high **change failure rate** and a slow **time to restore service**. A
strong answer notes this is a red flag, not a success story: shipping often
is only valuable if it's also safe. High deployment frequency with a 25%
change failure rate suggests the pipeline optimizes for speed without
enough automated testing, review discipline, or safe-rollout practice (e.g.
canary/gradual rollout) to catch problems before they reach all users. The
slow time to restore service compounds the damage — frequent failures that
also take a long time to fix mean the team is spending much of its time
firefighting rather than shipping value. DORA's research finding that speed
and stability aren't inherently in tension implies this team has room to
improve stability without necessarily slowing down, if it invests in the
right practices (smaller changes, stronger automated testing, faster
rollback mechanisms).

---

**6.** The lead time for this change is approximately **23 hours and 20
minutes** (10:00 AM one day to 9:20 AM the next), even though the actual
build-test-deploy mechanics took only about 25 minutes once a human looked
at it. This tells you the bottleneck in this team's loop isn't automation —
build and test are already fast — it's the **human review queue**. The gap
between "tests pass" and "someone reviews it" is where nearly all of the
lead time is being spent, which points toward process fixes (faster review
SLAs, smaller pull requests, more reviewers, review reminders) rather than
more pipeline automation.
