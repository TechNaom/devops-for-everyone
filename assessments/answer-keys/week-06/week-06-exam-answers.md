# Week 6 Written Exam: Answers

Questions: [`week-06-exam.md`](../../written-exams/week-06-exam.md)

**1.** (4 points)

- The network plugin of the cluster doesn't enforce policies.
- The selector matches no pod. Both happen without any error.

**2.** (4 points)

- When each copy needs a fixed name and its own storage, as with databases or vector stores.
- After a restart it gets back its own volume.

**3.** (4 points)

- 4 × 90 / 60 = 6.
- The result is always rounded up.

**4.** (4 points)

- The work happens on the graphics card. The CPU can be idle while the queue grows.
- Better: length of the queue, waiting time or memory of the card. And start early, because loading a model takes minutes.

**5.** (4 points)

- Quota: the sum of everything in a namespace.
- LimitRange: a single pod or container. It also fills in values that are missing.

**6.** (7 points)

- A quota for each namespace.
- A higher PriorityClass for live traffic, a low one for experiments. The low one is pushed out when it gets tight.
- Rights for who may use the high priority. Otherwise everybody takes it.
- Experiments save their state regularly, so being pushed out costs little.

**7.** (7 points)

- The health check only sees that an answer comes, not whether it is good.
- Canary, for example 5 % for some hours, then 25 %, then all.
- Limits written down before the start: errors, time, and a measure of quality on samples.
- A clear way back, with the old version still loaded.

**8.** (6 points)

- First everything is closed, then the one door is opened. Name lookups (DNS) still work.
- It is said how you test that the policy really works.
