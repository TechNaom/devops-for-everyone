# Scenario: Eval Infrastructure for All of north-relay

The long-form incident from this session's lesson is closed. The bad update was rolled back, and
`eval_pipeline_gate.py` now runs before each release. On its first morning the new gate looked at the whole
product and blocked nearly everything.

It is right. `north-relay` runs **8 AI features**, and only 4 of them have a golden set. You find all the numbers in
`eval-coverage-baseline.json`, as they stood on 2026-06-01.

**Your job is to write the plan for the next quarter.**

## What you have

- **2 eval engineers.** In one quarter they can build **3 new golden sets** and refresh **3 existing ones**. Not more.
- **10 hours of human review a week**, by people who know the product. Reading a short reply takes about 2 minutes,
  a long sales sequence about 5.
- **The policy from the lesson:** no golden set older than 120 days, and no shipped feature without one after a grace
  period of 30 days.

## What makes it hard

- **Four features have no golden set, and you can build three.** One stays open, and you have to say what protects it
  until its turn comes.
- **The busiest feature is not the most dangerous one.** `short-reply-drafting` is used 420,000 times a week, and a
  person reads every reply before it goes out. `long-form-sequence-drafting` is used 60,000 times, and its mails go
  out under the customer's name.
- **Not every finding is the same work.** A failing suite, an old set and a missing set need three different repairs.
- **A deadline nobody has noticed yet.** One set that is fine today will be too old in less than three weeks. Find it.
- **The gate has to stay on.** If it blocks every release for a month, the teams will ask to switch it off, and they
  will have a point.

## What the Core exercise doesn't cover

The Core exercise finds the gaps. This project decides which gap to close first, and how people go on working in the
meantime. No script can answer that. You weigh harm, use and speed of release against each other, and you
write down what you chose *not* to do.
