# Session 1.5 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Blameless postmortems aren't primarily about kindness or HR compliance (A and C), and they're not a policy of zero accountability under any circumstances (D — see question 6's related point about performance conversations happening separately from the postmortem itself). The actual mechanism is information elicitation: when individual blame is on the table, people rationally withhold, soften, or reframe the details that most matter, so the organization never learns the true chain of conditions that produced the failure. If a learner picks A, it's worth clarifying that "nicer" is a side effect, not the reason the practice exists or the reason it matters operationally.

---

**2. Grading guidance**

A strong answer states the precise definition: psychological safety is the shared, team-level belief that the team is a safe environment for interpersonal risk-taking — admitting a mistake, asking a question that might sound obvious, or flagging a colleague's error — without fear of embarrassment or punishment. It's a team property, not an individual personality trait. The measurable connection: teams with low psychological safety systematically under-report near-misses (since reporting one invites the same scrutiny as an actual incident) and produce thinner postmortems that stop at a safe, shallow technical cause rather than surfacing the real organizational conditions — which means the same failure mode is more likely to recur. Partial credit for a vague "makes people comfortable" answer that doesn't connect to the reporting/recurrence mechanism.

---

**3. Answer: C**

The separation exists because real incidents typically involve several independently necessary conditions running in parallel (a monitoring gap, a missing second reviewer, an environment that doesn't match production at scale, an untested rollback path, say) rather than one clean linear chain. Folding everything into a single "root cause" narrative tempts a tidy story that picks one thread and silently discards the others — which means the resulting action items only address part of the real risk. B is a common misreading worth flagging directly if chosen — "Contributing Factors" is about conditions and mechanisms, never about assigning responsibility to individuals; that would reintroduce exactly the blame dynamic the whole practice exists to avoid.

---

**4. Grading guidance**

Two limitations to look for: (1) "5 Whys" can stop too early — five is an arbitrary number, and treating it as a hard stop produces a postmortem that lands on a technical detail ("the config was wrong") instead of pushing to the organizational condition that made that detail possible ("there was no validation step or second reviewer that would have caught it"). (2) "5 Whys" structurally encourages one answer per "why," producing a single linear chain, when most real incidents involve several independently necessary conditions in parallel — a linear chain silently drops every thread except the one being followed. A strong answer proposes the fix directly stated in the lesson: use "5 Whys" to go deep on any one thread, but pair it with an explicit, separate contributing-factors list that captures the other threads a single linear chain would lose.

---

**5. Grading guidance**

The five sections: **Summary** (a short, plain account of what broke and its impact, readable by someone who wasn't in the room), **Timeline** (a factual, timestamped reconstruction of what happened in order — deliberately free of judgment or blame language), **Root cause analysis** (the actual technical/process mechanism that produced the failure, not a name), **Contributing factors** (the plural, usually-several independently necessary conditions that combined to make the incident possible), and **Action items** (concrete, forward-looking fixes). A real action item requires an **owner** (a specific person, not "the team") and a **due date** (not "soon") — without both, it's a wish rather than something that will actually be checked on and completed.

---

**6. Grading guidance**

A strong answer explains the asymmetry directly: psychological safety takes a long, consistent track record to build but is disproportionately damaged by a single visible violation, especially from someone senior. The moment leadership reverts to "whose call was this" in one review, every engineer in the organization updates their belief about what's actually true — regardless of how many well-run blameless postmortems came before it, and regardless of what the template says on paper. The lesson people draw isn't "this was one bad review"; it's "blameless language applies until something politically sensitive is on the line, and then it doesn't" — which is exactly the fear that causes people to self-censor in the first place (see question 1/2). That's why leadership modeling blameless language consistently, especially when it's personally uncomfortable, isn't optional cultural polish — it's what determines whether the practice actually holds under the one kind of pressure that tests it for real.
