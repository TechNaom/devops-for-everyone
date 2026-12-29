# Week 8 Written Exam: Answers

Questions: [`week-08-exam.md`](../../written-exams/week-08-exam.md)

**1.** (4 points)

- With delivery a person decides when it goes live. With deployment it goes live by itself when all checks are green.
- Both need a package that is ready at any time.

**2.** (4 points)

- For a while you pay for two complete sets, and cards are expensive and scarce.
- The second model has to be loaded and warmed up before you can switch.

**3.** (4 points)

- Pull. A helper inside the cluster reads from Git and makes the changes itself.
- With push the pipeline outside holds a key that may write to the cluster.

**4.** (4 points)

- Synced: what runs is what stands in Git.
- Degraded: it doesn't work well. The order was carried out, but the order or the app has a fault.

**5.** (4 points)

- How real people react, because nobody sees its answers.
- So a canary comes after it. One doesn't replace the other.

**6.** (7 points)

- The GitOps helper sees that the cluster differs from Git and turns the change back (`selfHeal`).
- The right way: change it in Git, usually with `git revert`, with a quick review.
- If it must be done by hand, pause the sync openly, and bring the change into Git at once.
- The behaviour isn't a fault. It also protects you from forgotten changes.

**7.** (7 points)

- Wait. With 40 requests one single failure decides everything.
- A rule: decide only after a smallest number of requests and a smallest time.
- If something very bad happens, such as every request failing, go back at once in spite of that.
- For a model the quality of the answers belongs in the rule too.

**8.** (6 points)

- "Enough data?" is asked first.
- Bad quality alone is enough for ROLLBACK, and PROMOTE only comes after the last step was healthy.
