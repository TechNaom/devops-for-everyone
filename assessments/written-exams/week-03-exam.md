# Week 3 Written Exam: Continuous Integration

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-03-exam-answers.md`](../answer-keys/week-03/week-03-exam-answers.md) · [Web page](week-03-exam.html)

## Part A: Five short questions (4 points each)

**1.** Why does a healthy test pyramid have many small tests and few large ones?

**2.** What is the right key for a dependency cache, and what happens with a fixed word as the key?

**3.** Name three honest ways to deal with a flaky test, and one dishonest one.

**4.** A gate for a model has two checks. Which ones, and why is one not enough?

**5.** What does it mean to "build once", and which mistake does it prevent?

## Part B: Two situations (7 points each)

**6.** The pipeline of a team takes 42 minutes. End-to-end tests run first, then unit tests, then the style check. Developers have started to collect their changes for a big merge on Fridays.

*Explain how the pipeline causes the Friday merges, and rearrange it.*

**7.** The golden set gave 0.91 yesterday and 0.86 today. Nobody changed the model.

*Name three possible reasons, and say what has to be fixed in the pipeline so that this question is easy next time.*

## Part C: Make something (6 points)

**8.** Write a workflow file with three jobs: style, unit tests, model check. The model check may only start when the other two are green, and it must stop the merge below 0.85.
