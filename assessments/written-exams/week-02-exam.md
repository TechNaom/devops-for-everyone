# Week 2 Written Exam: Linux, Networking & Scripting

Forty points, about 60 minutes. Write your own answer first, on paper or in a file. Then open the answer and give yourself points. From 28 points on you can go to the next week. Below that, read once more the sessions where you lost points.

Answers: [`week-02-exam-answers.md`](../answer-keys/week-02/week-02-exam-answers.md) · [Web page](week-02-exam.html)

## Part A: Five short questions (4 points each)

**1.** A service doesn't start. Which two commands do you use first, and what does each one tell you?

**2.** A server is up, but customers can't reach it. In which order do you look, and why in this order?

**3.** What do the three parts of `set -euo pipefail` do?

**4.** Why is `subprocess.run(["ls", name])` safer than `subprocess.run(f"ls {name}", shell=True)`?

**5.** A training job has finished without an error. Why does this not prove that the graphics card was used?

## Part B: Two situations (7 points each)

**6.** A clean-up script contains `rm -rf $DIR/old`. On one server `DIR` was not set. The script runs every night, without anybody watching.

*Say exactly what happened, and name three changes that make the script safe.*

**7.** You changed the address of `shop.example` an hour ago. Half of the customers still see the old server. A colleague says that DNS is broken.

*Explain what is going on, and what should have been done the day before.*

## Part C: Make something (6 points)

**8.** Write a script (Bash or Python) that checks one thing about a server, for example free disk space. It must print one clear line, send problems to stderr, and end with 0 for good, 1 for bad and another number when it couldn't check.
