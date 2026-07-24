<!--
  Copy this file into .github/POSTMORTEM_TEMPLATE.md in your own repo.
  It's a reusable template, not a one-off worksheet: the next time
  something breaks, duplicate it (e.g. into docs/postmortems/2026-08-03-checkout-outage.md),
  fill it in, and open it as a normal pull request like anything else in
  this repo, so the whole team can see and comment on it.

  This is blameless by design. If any sentence you write names a specific
  person or team as "the problem," rewrite it to describe the systemic gap
  that made that mistake possible, or made it matter as much as it did.
  Individuals make mistakes in every organization, every week. This
  document's job is to find out why the *system* let a normal, human-scale
  mistake turn into an incident — see Session 1.5.
-->

# Postmortem: [one-line incident title]

**Incident date:** [YYYY-MM-DD]
**Postmortem author(s):** [names]
**Severity:** [e.g. SEV-1 / SEV-2 / SEV-3 — define your own scale in branching-strategy.md or a separate doc]
**Status:** [Draft / Under review / Final]

---

## 1. Summary (one paragraph, for someone who will never read past this section)

*What broke, for how long, who or what was affected, and the current status of the fix.
Write this last, after finishing every other section — it's easier to summarize accurately
once the full picture below is done.*

```


```

## 2. Immediate trigger (what technically happened)

*The specific technical event that directly set off the incident. Not why the system allowed
it to happen — that's Section 4. Just: what happened, mechanically.*

```


```

## 3. Timeline of detection and response

*When was the problem first detectable, even if nobody caught it yet? When was it actually
detected, and how (an alert, a customer report, a teammate noticing)? When was it mitigated?
When was it fully resolved? The gaps between these times are data, not filler.*

| Time (UTC) | Event |
|---|---|
| | Problem becomes detectable |
| | Problem actually detected, and how |
| | Mitigation begins |
| | Mitigated / customer impact ends |
| | Fully resolved |

## 4. Systemic analysis — Flow

> Flow asks: was any team or stage optimizing itself in a way that ignored its effect on the
> whole system, or was there an unowned handoff between stages?

- What team, stage, or automated gate was missing, bypassed, or optimizing locally?
- Where was there a handoff nobody owned end to end?

```


```

## 5. Systemic analysis — Feedback

> Feedback asks: how quickly, and from how close to the actual cause, did the first real
> signal of a problem arrive? What signal *could* have existed earlier — a required CI check,
> a canary, a monitoring alert tied to a real SLO — but didn't?

```


```

## 6. Systemic analysis — Continual Learning

> Continual Learning asks: has this organization seen a version of this failure before, and
> if so, what did it actually learn from it last time? What would need to be true of this
> process for the *next* team to benefit from what this incident teaches?

```


```

## 7. Concrete follow-up items

*At least three. Each one must be specific and checkable — someone should be able to verify,
weeks from now, whether it was actually done. "Communicate better" or "be more careful" are
not acceptable entries.*

| # | Action | Owner | Due | Status |
|---|---|---|---|---|
| 1 | | | | Not started |
| 2 | | | | Not started |
| 3 | | | | Not started |

## 8. One-sentence summary for leadership

*The single sentence you'd want someone with no time to read the rest of this document to
walk away with. It should name a systemic gap and its fix — never "person X made a mistake."*

```


```
