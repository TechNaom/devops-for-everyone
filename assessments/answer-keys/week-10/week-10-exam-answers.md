# Week 10 Written Exam: Answers

Questions: [`week-10-exam.md`](../../written-exams/week-10-exam.md)

**1.** (4 points)

- Metrics: is something wrong, and since when?
- Traces: where on the way?
- Logs: what exactly happened there?

**2.** (4 points)

- Latency, traffic, errors, saturation.
- Saturation: how full it is.

**3.** (4 points)

- 30 × 24 × 60 = 43,200 minutes. 0.1 % of that is 43.2 minutes.

**4.** (4 points)

- A slow model disappears behind two quick ones.
- So one curve for each model, and p95 or p99 instead of the average.

**5.** (4 points)

- Customers suffer as long as it lasts. A rollback often helps without knowing the reason.
- The logs and numbers are still there afterwards.

**6.** (7 points)

- Longer prompts or answers, for example after a change of the prompt, or too much text from the search.
- Quality got worse: a new model version or an old index.
- Missing: words and cost per request, a quality sample, the rate of "again" and thumbs down.
- Alarms on these signals, for each model and version.

**7.** (7 points)

- The rule written down earlier decides, not the loudest voice: slow down, only repairs, or a very small canary.
- First look at what used up the budget.
- A budget that is always full says: we may dare more, or the goal is too low.

**8.** (6 points)

- The first real step brings back the last good version of model, prompt or index.
- It has a person who leads, a time for the next message, and a check that it really got better.
