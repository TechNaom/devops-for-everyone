# Architect-Level Postmortem Worksheet (Multi-Team)

**Incident:** The Reporting Pipeline Outage
**Author(s):** _______________________________________________

> This is the harder, Pro-path version of the Core exercise's worksheet. The
> failure here crosses four teams, none of whom individually did anything
> clearly "wrong" in isolation. Your job is not just to diagnose the
> incident — it's to identify where Flow, Feedback, and Continual Learning
> broke down **per team**, and then propose the kind of fix an architect,
> not any single team, would actually be accountable for building.

---

## 1. Per-team breakdown

For each team below, answer: what did this team do that was locally
reasonable, and what did they lack visibility into that made it
unreasonable in the context of the whole system?

### Checkout Team

```


```

### Data Platform Team

```


```

### Inventory Service Team

```


```

### Finance/Reporting Team

```


```

## 2. Flow — where did local optimization break the whole system?

Identify at least two distinct points where a team made a locally sensible
decision that nonetheless degraded the system as a whole. Be specific about
*which* decision and *why* it looked reasonable in isolation.

```



```

## 3. Feedback — trace the actual signal delay

Build a short timeline of "when was this problem first technically
detectable" vs. "when did a human with the ability to act on it actually
know." Identify every point along that gap where a faster or better-routed
signal could have closed it — not just the first one you notice.

| Detectable since | Actually known by | Gap | What signal was missing |
|---|---|---|---|
|   |   |   |   |
|   |   |   |   |

## 4. Continual Learning — is this a new risk, or an accepted one?

The scenario states this risk was privately known ("everyone knows schema
changes aren't formally communicated") before this incident made it visible.
Explain what this tells you about the organization's Continual Learning
practice *before* this incident happened — was there a mechanism for an
informally known risk to surface and get prioritized before it caused an
outage?

```



```

## 5. The architect-level fix

This is the section that distinguishes this worksheet from the Core
exercise. For each proposed fix below, name **which team or role would own
it**, and explain why it needs to be owned above the level of any single
team involved in this incident (i.e., why the Checkout Team alone fixing
its own schema-change process wouldn't be sufficient).

1.
2.
3.

## 6. One-paragraph executive summary

Write the summary you'd bring to a cross-team leadership review — one that
names the systemic, cross-team gap (not any one team's specific mistake)
and the org-level investment needed to close it.

```



```
