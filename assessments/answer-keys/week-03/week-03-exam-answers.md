# Week 3 Written Exam: Answers

Questions: [`week-03-exam.md`](../../written-exams/week-03-exam.md)

**1.** (4 points)

- Small tests are quick, cheap and say exactly what is broken.
- Large ones are slow and shaky. Too many of them, and people stop believing a red build.

**2.** (4 points)

- A hash of the lockfile: when the packages change, the key changes too.
- With a fixed word the old packages stay for ever, and the build tests something else than you think.

**3.** (4 points)

- Repair it, put it aside openly with an owner and a date, or delete it.
- Dishonest: press "run again" until it is green.

**4.** (4 points)

- A floor: it must be good enough on its own. A comparison: it must not be worse than the model that runs today.
- With only the floor, a model may get a little worse each time. With only the comparison, a bad old model lets bad new ones through.

**5.** (4 points)

- One build makes one package, and the same package moves through all stages.
- If you build again for production, you release something that nobody tested.

**6.** (7 points)

- Slow feedback makes small merges expensive, so people collect them. The batches get large, and the merges get dangerous.
- Order: style check (seconds), unit tests, integration tests, end-to-end tests. Stop at the first failure.
- Cache by lockfile, run independent jobs at the same time, and turn some end-to-end tests into smaller ones.
- A target, for example a first answer in under 10 minutes.

**7.** (7 points)

- Possible: the golden set changed, the judge or its prompt changed, a library changed, randomness in the run.
- Pin and version: data, golden set, judge, libraries and seed.
- Write all versions beside each result. Then a comparison takes a minute.

**8.** (6 points)

- `needs:` stands at the model check.
- The number is compared in code, and the job ends with an error below the limit. A printed warning is not enough.
