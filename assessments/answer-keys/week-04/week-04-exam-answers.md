# Week 4 Written Exam: Answers

Questions: [`week-04-exam.md`](../../written-exams/week-04-exam.md)

**1.** (4 points)

- No. A container is an ordinary process with its own view of the system, and it shares the kernel of the host.
- A virtual machine has its own kernel: heavier and slower to start, but with a stronger wall.

**2.** (4 points)

- Each line is a layer, and a changed layer makes all later ones new.
- The code changes every hour, the packages seldom. So the slow installation stays in the cache.

**3.** (4 points)

- They land as a normal user, so they can write and install less.
- If they break out of the container, they aren't root on the host either.

**4.** (4 points)

- Each build, each push and each start has to move it, also when only one line of code changed.
- Keep it outside, fetch it at the start, compare its checksum, and only then say "ready".

**5.** (4 points)

- A tag is a name that can be moved to another image, also `latest`.
- A digest is worked out from the content. It always means the same image.

**6.** (7 points)

- After the restart the server fetched `latest` again, and the name points to a newer image by now.
- Use fixed versions or digests in production.
- Forbid moving released tags in the registry.
- To go forward, move the same tested digest from trial to live.

**7.** (7 points)

- Change to a small base image. Most findings sit in packages nobody uses.
- Multi-stage build, so that compilers and tools stay behind.
- Stop the build only for critical holes with a repair available. The rest goes on a list with an owner.
- Scan stored images again on a schedule, because new holes get known for old images.

**8.** (6 points)

- The second stage has no compiler and no source it doesn't need.
- `USER` stands before `CMD`, and there is no `latest`.
