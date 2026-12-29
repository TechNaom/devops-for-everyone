# Week 2 Written Exam: Answers

Questions: [`week-02-exam.md`](../../written-exams/week-02-exam.md)

**1.** (4 points)

- `systemctl status name`: the state now, with the last few lines.
- `journalctl -u name`: the whole story with times.

**2.** (4 points)

- DNS, routing, health check of the load balancer, firewall, the application.
- Each layer stands before the next one. If the name already leads to a wrong address, the application doesn't matter yet.

**3.** (4 points)

- `-e`: stop when a command fails.
- `-u`: a variable that isn't set is an error, not an empty word.
- `-o pipefail`: a pipe fails when any part of it fails, not only the last one.

**4.** (4 points)

- With the list no shell reads the text, so `;` or `|` in the name are only letters.
- With `shell=True` a name such as `x; rm -rf data` becomes a second command.

**5.** (4 points)

- If versions don't fit, the framework can quietly use the CPU and still give a right result, only much slower.
- Proof: utilization in `nvidia-smi` during the run, and what the framework itself says about its device.

**6.** (7 points)

- The empty variable made the command `rm -rf /old`. With `rm -rf $DIR/*` it would have been the whole disk.
- `set -euo pipefail` stops at the missing variable.
- Quotes and a check before deleting: does the folder exist, is the path the one we expect?
- It writes to stderr and ends with a code of its own, so that the scheduler can raise an alarm.

**7.** (7 points)

- Nothing is broken: many resolvers keep the old answer until its TTL is over.
- The day before: make the TTL small, for example 60 seconds, wait for one old TTL, then change the address.
- Keep the old server running until its traffic has gone.

**8.** (6 points)

- The three results are different, and "could not check" is never reported as "good".
- Running it twice changes nothing on the server.
