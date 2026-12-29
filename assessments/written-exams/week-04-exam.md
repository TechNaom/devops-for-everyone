# Week 4 Written Exam: Containers Deep Dive

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-04-exam-answers.md`](../answer-keys/week-04/week-04-exam-answers.md) · [Web page](week-04-exam.html)

## Part A: Five short questions (4 points each)

**1.** Is a container a small virtual machine? Explain the difference in two sentences.

**2.** Why do you copy `requirements.txt` before the rest of the code in a Dockerfile?

**3.** A container runs as root by default. What changes for an attacker when you add `USER app`?

**4.** Why don't you put a model of 14 GB into the image?

**5.** What is the difference between a tag and a digest?

## Part B: Two situations (7 points each)

**6.** Production runs `shop:latest`. Last night a server restarted, and since then it behaves differently from the others. Nobody released anything.

*What happened, and how do you make sure that it can't happen again?*

**7.** The scanner reports 214 holes in an image. The team is tired and wants to switch it off.

*Give them a plan for one week that keeps the scanner and brings the number down.*

## Part C: Make something (6 points)

**8.** Write a Dockerfile with two stages for a small web app: build in the first, run in the second, as a normal user, with a fixed base version.
