# Week 7 Written Exam: Answers

Questions: [`week-07-exam.md`](../../written-exams/week-07-exam.md)

**1.** (4 points)

- `terraform plan` compares the code, the state and reality, and shows the difference. This is called drift.
- It wants to close the port again. If the port is needed, it has to go into the code.

**2.** (4 points)

- It holds what Terraform believes exists, and connects code with real things.
- Passwords and keys can stand in it in plain text, even with `sensitive = true`.

**3.** (4 points)

- Without it you get whatever is newest at the next `init`, without having looked at it.
- With a fixed version you decide when you move on, and you see it in the pull request.

**4.** (4 points)

- The second one waits until the first has finished and the state is right again.
- Shared storage alone doesn't prevent it. Both could work with the same old state.

**5.** (4 points)

- Good: training that saves its state and can go on later.
- Bad: a live service with few copies, because the card can be taken away at short notice.

**6.** (7 points)

- For Terraform a new name can mean another thing: the database gets deleted and an empty one is built.
- Read the plan line by line and look for `must be replaced`.
- Use a `moved` block or `state mv` if only the name in the code changes.
- `prevent_destroy` and a backup for everything that holds data.

**7.** (7 points)

- Team and project become required variables with a check. Without them `plan` stops.
- The labels are set in the module, and nobody can override them.
- Old machines: a list, a date, ask, stop first and delete only later.
- A few minutes of trouble for one person are cheaper than a search at the end of the month.

**8.** (6 points)

- A `validation` block with a message that helps.
- Both uses have their own state or their own names, and the module has a fixed version.
