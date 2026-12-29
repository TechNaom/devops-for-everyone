# Week 6 Written Exam: Kubernetes at Production Scale

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-06-exam-answers.md`](../answer-keys/week-06/week-06-exam-answers.md) · [Web page](week-06-exam.html)

## Part A: Five short questions (4 points each)

**1.** You write a NetworkPolicy, and nothing changes. Name two possible reasons.

**2.** When do you take a StatefulSet and not a Deployment?

**3.** HPA: 4 copies, 90 % measured, 60 % wanted. How many copies come out?

**4.** Why is CPU a bad signal for scaling a server for language models?

**5.** What does a ResourceQuota limit, and what does a LimitRange limit?

## Part B: Two situations (7 points each)

**6.** Three teams share 8 GPUs. On Monday the live chat couldn't start a new pod, because a student's experiment had taken 6 cards over the weekend.

*Design the rules so that this can't happen again, and so that the experiment may still use free cards.*

**7.** A new model version passes all health checks. After two hours at 100 % people complain that the answers are worse.

*Say what the health check can't see, and plan the next rollout with numbers.*

## Part C: Make something (6 points)

**8.** Write the rules for a new team's namespace: a quota with 2 GPUs, default values for memory, and a NetworkPolicy that lets only the gateway in.
