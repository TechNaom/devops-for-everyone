# Week 7 Written Exam: Infrastructure as Code

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-07-exam-answers.md`](../answer-keys/week-07/week-07-exam-answers.md) · [Web page](week-07-exam.html)

## Part A: Five short questions (4 points each)

**1.** Somebody opened a port by hand in the web console. How does Terraform notice, and what does it want to do?

**2.** What is the state file for, and why must not everybody be able to read it?

**3.** Why do you give a module a fixed version?

**4.** Two people run `apply` at the same moment. What does a lock do?

**5.** When is a spot card a good choice, and when a bad one?

## Part B: Two situations (7 points each)

**6.** The plan says: `1 to add, 0 to change, 1 to destroy`. The colleague only wanted to rename the database and is about to type yes.

*What is about to happen, and what should they do?*

**7.** The bill for GPUs was 40,000. For 13,000 nobody knows which team used them.

*Show how the code can prevent this from now on, and what you do about the old machines.*

## Part C: Make something (6 points)

**8.** Write a small module for a storage bucket with the inputs `team` and `environment`. Only `dev`, `staging` and `prod` are allowed. Use it twice.
