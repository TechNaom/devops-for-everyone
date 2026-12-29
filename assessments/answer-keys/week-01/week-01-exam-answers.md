# Week 1 Written Exam: Answers

Questions: [`week-01-exam.md`](../../written-exams/week-01-exam.md)

**1.** (4 points)

- Flow: the whole road from an idea to the customer gets faster, not only one stage.
- Feedback: a problem shows up quickly and close to the change that caused it.
- Continual learning: a failure is used to improve the system, without looking for somebody to blame.

**2.** (4 points)

- Speed: deployment frequency and lead time for changes.
- Stability: change failure rate and time to restore service.
- Good teams are good at both. The same habits help both.

**3.** (4 points)

- Work comes to the main branch every day, also when a feature isn't finished.
- The flag keeps the unfinished part switched off for customers, so main can always be released.

**4.** (4 points)

- Its behaviour depends on data and on the world. When customers, words or products change, the same model meets questions it wasn't made for.
- This is called drift. It needs monitoring of quality, not only of errors.

**5.** (4 points)

- Most incidents need several conditions at the same time. Each one is a contributing factor.
- With only one "root cause" you repair one thread and leave the others in place.

**6.** (7 points)

- The mechanism instead of the name, for example: "The pipeline allowed a release without an integration test, and there was no automatic rollback."
- At least two contributing factors, such as no check before the merge, no alarm for the first 20 minutes, no second person who knew the service.
- Action items with an owner and a date, and something in the system changes, not somebody's carefulness.
- With blame, people hide details next time, and exactly these details are needed.

**7.** (7 points)

- Large batches hide many conflicts, and all of them appear at once at the end. More time makes the batch even bigger.
- Steps such as: small pull requests that live for a day or two, a required check on main, feature flags for unfinished work.
- A number to see whether it helps: lead time or deployment frequency, measured before and after.

**8.** (6 points)

- All stages are there: commit, build, test, package, deploy, operate, feedback.
- At least three stages have an automatic check, and the end leads back to the beginning.
