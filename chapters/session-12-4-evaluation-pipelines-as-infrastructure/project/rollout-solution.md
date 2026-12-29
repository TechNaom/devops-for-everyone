# Model Solution: Eval Infrastructure for All of north-relay

This is one good plan, not the only one. Judge yours by its reasons.

## Part 1 — What kind of gap is it?

| Feature | Kind of gap on 2026-06-01 | What has to be repaired |
|---|---|---|
| short-reply-drafting | fine (set is 27 days old, 0.94) | nothing |
| subject-line-suggestions | fine today, 101 days old | the test, soon: the gate blocks it from 2026-06-21 |
| ticket-triage | old: 273 days, although it scores 0.91 | the test |
| thread-summarization | missing: live for 173 days | the test |
| long-form-sequence-drafting | missing: live for 77 days | the test |
| multi-language-drafting | missing, in the grace period: live for 12 days, until 2026-06-19 | the test |
| sentiment-escalation-routing | failing: 0.78, needs 0.85, on a set that is 12 days old | **the feature** |
| meeting-notes-extraction | missing: live for 119 days | the test |

`sentiment-escalation-routing` is the one that people sort wrongly. Its test is fresh and says that the feature is not
good enough. Eval engineers can't fix that. It belongs to the feature team, today: an angry customer who never
reaches a person is real harm.

## Part 2 — The three new golden sets

1. **long-form-sequence-drafting.** High harm, three releases a month, and it has already hurt customers. The mails
   that were reported in the two bad weeks are the best first examples you can get.
2. **multi-language-drafting.** High harm, the most frequent releases of the four, and the sender can't see the
   mistake, because they don't speak the language. Its grace period ends on 2026-06-19, so start now. Build it for the
   two languages with the most use first, and say openly that the others are not covered yet.
3. **thread-summarization.** Medium harm, more use than the other two, and live for 173 days without any test.
4. **meeting-notes-extraction stays open.** It is used inside the company only, 6,000 times a week, and a colleague
   corrects a mistake at once. Until next quarter the owning team reads 10 results before each of its monthly
   releases and signs for it. This is a written exception with an end date, not silence.
5. **Examples** come from real use with names and addresses taken out, plus every case that went wrong. Start with 50
   good ones. Somebody who knows the job decides what a good answer is: a salesperson for the sequences, a native
   speaker for each language. Two people judge the first 50 separately. Where they disagree, the rule is not clear yet.

**The common mistake:** starting with the most used feature. `short-reply-drafting` has seven times the use of the
sequences, a fresh set, and a person who reads each reply.

## Part 3 — Keeping them fresh

1. `ticket-triage` in the first two weeks, because it is already too old. `subject-line-suggestions` before 2026-06-21.
   `short-reply-drafting` before 2026-09-03, when it is over 120 days as well.
2. A refresh does not throw everything away. Keep about two thirds, so that you can compare with the past. Replace the
   rest with new real cases, take out what the product no longer does, and give the set a new version. Run the *old*
   model on the new set once, otherwise you can't tell a harder test from a worse model.
3. The team that owns the feature owns its set, with one name in the file. The gate warns at 90 days and blocks at 120.
   A block without a warning would be unfair, and unfair gates get switched off.

## Part 4 — People and machines

1. The 10 hours a week:

   | Feature | Examples a week | Minutes each | Hours |
   |---|---|---|---|
   | long-form-sequence-drafting | 40 | 5 | 3.3 |
   | multi-language-drafting | 60 | 3 | 3.0 |
   | sentiment-escalation-routing | 50 | 2 | 1.7 |
   | thread-summarization | 20 | 4 | 1.3 |
   | **Together** | **170** | | **9.3** |

   The rest is left for the week when something burns.
2. Automatic scoring is enough for `ticket-triage` (the right queue is known afterwards) and for
   `subject-line-suggestions` and `short-reply-drafting` (low harm, a person reads them). It is not enough where tone and
   meaning count and nobody checks before sending.
3. Let the judge score the same examples your people have scored, every month. Write the agreement down. If it falls
   under the agreement your people have with each other, repair the judge before you believe its numbers. The judge's
   prompt and model have a version, like the set.

## Part 5 — The first four weeks

1. The gate blocks from day one for *failing* suites. For *old* and *missing* it warns for four weeks, then it blocks too.
   Everybody gets the date on day one. `long-form-sequence-drafting` is the exception to the kindness: no new release
   until its first 50 examples exist, because we know what happens.
2. An exception needs the head of the feature team and an eval engineer. It lasts 30 days at most, stands in the same
   repository as the gate, and the gate prints it in every report. After 30 days it ends by itself.
3. **"A feature is not finished until the gate knows its name."** The list of shipped features is filled by the release
   itself, not by hand. On the day something ships without a set, the clock of 30 days starts, and everybody can see it.

## Compare with your own answer

- Did you send the failing feature to the feature team, and not to the eval engineers?
- Did you find the set that is too old from 2026-06-21?
- Is there a written protection for the feature that got nothing?
- Would a release still be possible on Monday?
