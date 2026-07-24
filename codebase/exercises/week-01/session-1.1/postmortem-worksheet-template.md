# Blameless Postmortem Worksheet

**Incident:** _______________________________________________
**Date completed:** _______________________________________________
**Author(s):** _______________________________________________

> Reminder before you start: this worksheet is blameless by design. If any
> sentence you write names a specific person or team as "the problem,"
> rewrite it to describe the systemic gap that made that person's mistake
> possible or made it matter as much as it did. Individuals make mistakes
> in every organization, every week — the postmortem's job is to find out
> why the *system* let a normal, human-scale mistake turn into an incident.

---

## 1. What happened (the immediate trigger)

Describe, in a few sentences, the specific technical event that directly
triggered the incident. Stick to what happened, not why the system allowed
it to happen — that's the next section.

```



```

## 2. Timeline of detection and response

When was the problem first detectable (even if nobody caught it yet)?
When was it actually detected? When was it resolved? Note the gaps between
each of those — that gap *is* the data.

| Time | Event |
|------|-------|
|      |       |
|      |       |
|      |       |

## 3. Systemic analysis — Flow

> Flow asks: was any team or stage optimizing itself in a way that ignored
> its effect on the whole system?

- What team or stage was optimizing locally, without visibility into how its change would affect the rest of the pipeline?
- Where was there a handoff (between teams, between environments, between a deploy calendar and a business event) that nobody owned end to end?

```



```

## 4. Systemic analysis — Feedback

> Feedback asks: how quickly, and from how close to the actual cause, did
> the first real signal of a problem arrive?

- What signal *could* have existed earlier than the one that actually fired (a CI check, a staging environment representative of real traffic, a canary rollout, a shared dashboard)?
- Who currently has visibility into the health of the system(s) this incident touched, and who *should* have that visibility but doesn't?

```



```

## 5. Systemic analysis — Continual Learning

> Continual Learning asks: has this organization seen a version of this
> failure before, and if so, what did it actually learn from it last time?

- Has anything like this happened before? If so, what was the fix last time — was it specific to one team/caller, or did it address the underlying shared risk?
- What would need to be true of this organization's postmortem process for the *next* team to benefit from what this incident teaches, not just this one?

```



```

## 6. Concrete follow-up items

List at least three. Each one must be specific enough that someone could
check, a month from now, whether it was actually done. "Communicate
better" or "be more careful" are not acceptable entries here.

1.
2.
3.

## 7. One-sentence summary for leadership

Write the single sentence you'd want a VP with no time to read the whole
document to walk away with. It should describe a systemic gap and its fix
— not "team X made a mistake."

```


```
