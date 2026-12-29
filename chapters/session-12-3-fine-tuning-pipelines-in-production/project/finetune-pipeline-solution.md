# Model Solution: Fine-Tuning Pipeline for ferrovia's Full Portfolio

This is one good answer, not the only one. Judge yours by its reasons.

## Part 1 — Which models need a critical-aware gate, and which don't?

| Model | Critical subcategories | Gate today | Critical-aware gate? | Why |
|---|---|---|---|---|
| content-moderation-model | self-harm-adjacent, csam-adjacent | aggregate-only | **Yes, first** | The incident happened here. A miss harms a person, and the category is so small that the average cannot show it. |
| fraud-risk-scorer | high-value-fraud, account-takeover | none | **Yes, second** | Rare and very costly cases, high traffic, and no gate at all. It is the next `v14` waiting to happen. |
| support-ticket-router | legal-compliance-escalation | aggregate-only | **Yes, third** | A legal case in the wrong queue can miss a deadline. Medium traffic, so it comes after the other two. |
| spam-filter-model | none | aggregate-only | No | A miss is annoying and spread evenly. The average shows it. |
| recommendation-ranker | none | aggregate-only | No | A worse ranking costs money, not safety, and shows quickly in clicks. |
| churn-prediction-model | none | none | No, but it needs a plain gate | No critical slice, but "none" is not an acceptable state. |
| internal-code-review-assistant | none | none | No, but it needs a plain gate | Only colleagues use it, and they tell you the same day. |

The order matters as much as the yes or no. `fraud-risk-scorer` had no incident in 90 days. With no gate, that
only means that nobody has seen one.

**The common mistake:** giving all seven the heavy gate "to be safe". Somebody then has to invent critical
categories for a recommendation ranker, the gate blocks on noise, and people learn to press "ignore".

## Part 2 — Canary rollout policy per model

| Model | Canary | How long | Why |
|---|---|---|---|
| content-moderation-model (4 a month) | 5 % | 48 hours, **and** at least 300 self-harm-adjacent cases checked | The time alone proves nothing for a category with 3 % of the volume. Count the rare cases, not the hours. |
| fraud-risk-scorer (2 a month) | 5 %, after 3 days as a shadow | 7 days | Whether a payment was fraud is often known only days later. Two releases a month leave the time. |
| support-ticket-router (3 a month) | 10 % | 72 hours, a person looks at every ticket routed to or away from legal | Few cases, so a person can really read them all. |

**The four models without a critical-aware gate still get a canary.** A gate tests what you thought of. A canary
finds what you did not: a slow model, a wrong setting, a crash. But it can be light: 10 % for 24 hours for
`spam-filter-model`, 10 % for 12 hours for `recommendation-ranker` (it is released eight times a month), and one
team for a day for `internal-code-review-assistant`. `churn-prediction-model` serves no live traffic of its own,
so compare its list with the list of the old model before anybody acts on it.

## Part 3 — The rollback runbook

**1. What has to be true at promotion time.** The registry knows the old champion by its fixed version, its files
are still there and still load, and switching is one change of a pointer. ferrovia needed 11 minutes for exactly
that reason. The nine days went into noticing, not into going back.

**2. The runbook.**

1. Say it aloud in the incident channel: which model, which version, since when. One person leads.
2. Read in the registry which version was champion before.
3. Point the model's `champion` label back to it. Do not train, do not repair, do not look for the reason yet.
4. Check that the serving system really runs the old version: ask it for its version, don't trust the label.
5. Send ten known critical cases through it, and look at the answers.
6. Freeze promotions for this model.
7. List what the bad version decided while it was live, and have the critical cases looked at again.
8. Only now look for the reason. Add the missed case to the eval set before the next candidate is trained.

Steps 1 to 5 need no knowledge about the model. That is what makes it work at three in the morning.

**3. What would still bring the nine days back.** Nobody watches quality *after* the promotion. The gate looks once,
before. The rollback starts when a person asks for it. Between the two there has to be a live check: a daily
sample per critical category, looked at by a person, with an alarm at a written limit.

## Part 4 — General rules, not just this portfolio

1. **When does a model need a critical-aware gate?** When two things are true together: a mistake in some category
   does harm that cannot simply be undone, **and** this category is too small to move the average. High stakes
   alone are not enough: if the dangerous category is half of all cases, the average already shows it.
2. **How long is a canary?** Until enough cases of the thing you fear have passed, and never longer than half the
   time to the next release. If both do not fit, release less often or test the rare cases as a shadow. A model
   with eight releases a month cannot have a canary of a week.
3. **How do four people serve 20 models?** The platform team owns the pipeline, the registry and the runbook. The
   owning team owns its categories, its limits and its eval set, and signs for them. A new model starts from a
   template with a plain gate. The platform team reviews only new or changed *critical* limits. If their queue is
   longer than a week, the template is not good enough yet.

## Compare with your own answer

- Did you put `fraud-risk-scorer` near the top although it had no incident?
- Does your canary for rare categories count cases, or only hours?
- Is there somebody in your plan who notices a bad model without a customer calling?
