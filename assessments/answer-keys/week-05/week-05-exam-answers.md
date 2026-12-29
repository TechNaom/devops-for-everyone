# Week 5 Written Exam: Answers

Questions: [`week-05-exam.md`](../../written-exams/week-05-exam.md)

**1.** (4 points)

- You write down the wish. A controller keeps comparing it with what is there.
- If one is missing, it starts one, whether a server broke or you raised the number. It is the same mechanism.

**2.** (4 points)

- Whether the selector of the Service is the same as the labels of the pods.
- A single wrong letter is enough, and no error is shown.

**3.** (4 points)

- By default it is only written in base64, and anybody can turn that back.
- It needs rights for reading (RBAC) and encryption in storage, or a vault in front of it.

**4.** (4 points)

- Memory: it is killed (`OOMKilled`).
- CPU: it is slowed down and lives on.

**5.** (4 points)

- The first one never started, because the image couldn't be fetched: wrong name or no permission.
- The second one started and ended again and again. Read `kubectl logs --previous`.

**6.** (7 points)

- `kubectl describe pod`, and read the events: `FailedScheduling`, `Insufficient nvidia.com/gpu`.
- A whole card has to be free on one server. Kubernetes waits, it doesn't report an error.
- Ways out: wait or free a card, add a server, give the job a better priority, or question whether it needs a card.

**7.** (7 points)

- Running only means that the process lives. The app may still be loading.
- A readiness probe is missing. Without it the Service sends customers at once.
- Also useful: `maxUnavailable: 0`, so that old pods stay until new ones are ready.

**8.** (6 points)

- The selector of the Service is the same as the label in the pod template.
- Each container has requests and limits. No setting is baked into the image.
