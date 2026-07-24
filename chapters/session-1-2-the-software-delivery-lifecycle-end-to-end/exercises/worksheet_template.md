# Worksheet: Trace a Change Through the Lifecycle

**The change I'm tracing:** _(one or two sentences describing the change —
e.g. "fixed a bug where discount codes with trailing whitespace silently
failed to apply")_

---

## Stage-by-stage trace

### 1. Commit
- What happened at this stage?
- Who / what was responsible?

### 2. Build
- What happened at this stage?
- Who / what was responsible?

### 3. Test
- What happened at this stage?
- Who / what was responsible?

### 4. Package
- What happened at this stage?
- Who / what was responsible?

### 5. Deploy
- What happened at this stage?
- Who / what was responsible?

### 6. Operate
- What happened at this stage?
- Who / what was responsible?

### 7. Feedback
- What signal (if any) came back from production?
- What did it change about what gets built next?

---

## Which DORA metrics apply?

For each metric, note whether this change's journey gives you a data point
for it, and what that data point would be (a number, or "not applicable —
no failure occurred," etc.):

| Metric | Applicable? | Data point from this change |
|---|---|---|
| Deployment frequency | | |
| Lead time for changes | | |
| Change failure rate | | |
| Time to restore service | | |

---

## Reflection

- Where in this trace did the change move fastest? Where did it stall or
  slow down the most?
- If this change had to move through the loop with **no** DevOps practice
  applied (manual testing phase, infra tickets, ops-owns-production), which
  stage would have changed the most, and how much slower would it likely
  have been?
