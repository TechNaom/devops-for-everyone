# Week 5 Written Exam: Kubernetes Fundamentals

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-05-exam-answers.md`](../answer-keys/week-05/week-05-exam-answers.md) · [Web page](week-05-exam.html)

## Part A: Five short questions (4 points each)

**1.** "I want three copies." Explain with this sentence what a control loop does.

**2.** A Service has no endpoints, although the pods are running. What do you check first?

**3.** Is a Kubernetes Secret encrypted?

**4.** What happens when a container uses more memory than its limit, and what when it uses more CPU?

**5.** What is the difference between `ImagePullBackOff` and `CrashLoopBackOff`?

## Part B: Two situations (7 points each)

**6.** A pod with one GPU has been `Pending` for an hour. The team says that the cluster is broken.

*Describe your steps, the most likely reason, and two ways out.*

**7.** A new version is rolled out. The pods are `Running`, but for two minutes customers get errors.

*Explain how that can be, and what is missing in the deployment.*

## Part C: Make something (6 points)

**8.** Write a Deployment and a Service for an app with two copies. It needs labels that fit, requests and limits, a readiness probe and one value from a ConfigMap.
