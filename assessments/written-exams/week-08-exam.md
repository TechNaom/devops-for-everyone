# Week 8 Written Exam: Continuous Delivery & GitOps

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-08-exam-answers.md`](../answer-keys/week-08/week-08-exam-answers.md) · [Web page](week-08-exam.html)

## Part A: Five short questions (4 points each)

**1.** Continuous delivery and continuous deployment: what is the one difference?

**2.** Why does blue-green cost more for a model on GPUs than for a web page?

**3.** Push or pull: which one needs fewer keys outside the cluster, and why?

**4.** Argo CD says `Synced` and `Degraded`. What does each word tell you?

**5.** What can a shadow test never show?

## Part B: Two situations (7 points each)

**6.** In the night somebody repairs the live system with `kubectl edit`. Two minutes later the fault is back. They repair it again, and it comes back again.

*Explain why, and describe the right way during an incident.*

**7.** A canary with 5 % has had 40 requests. One of them failed: 2.5 % errors. The limit is 1 %.

*Go on, wait or go back? Give reasons, and write a rule for the controller.*

## Part C: Make something (6 points)

**8.** Write the decision table of a canary controller: for each situation one of ADVANCE, HOLD, ROLLBACK, PROMOTE. Think of too few data, bad quality with good speed, and the last step.
