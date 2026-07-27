# Rollout Plan: `recsys-ranker` v1 → v2

Fill in every section below. Write in complete sentences with actual numbers — "watch latency closely" is not a rollback criterion; "roll back if p95 latency exceeds 150ms for 2 consecutive 5-minute windows" is.

## 1. Traffic-split progression

- Starting percentage for `v2`: ____
- Minimum evaluation window before stepping up: ____
- Full step schedule (e.g. 10% → 25% → 50% → 100%): ____
- Justification for why this progression (not a faster or slower one) fits this scenario: ____

## 2. Rollback criteria

| Category | Concrete numeric threshold | What breaching it would look like in practice |
|---|---|---|
| Infrastructure (error rate / latency) | | |
| Model-quality (prediction-distribution drift) | | |
| Business/task-specific (ranking quality) | | |

## 3. Monitoring signals backing each criterion

For each row above, name the actual metric/signal you'd wire up to detect a breach (not just "we'd notice"):

- Infrastructure: ____
- Model-quality drift: ____
- Business/task-specific: ____

## 4. Shadow traffic decision

Would you shadow-test `v2` before starting the live canary at all, given the scenario (strong offline eval, but a history of live-traffic surprises)? Yes/No, and why: ____

## 5. Why this isn't just a standard Kubernetes rolling update

One paragraph, tying your answer back to the five serving-specific concerns from Part 1 of the chapter: ____
