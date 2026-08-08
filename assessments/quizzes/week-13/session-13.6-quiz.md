# Session 13.6 Quiz: Capstone Demo Day & Program Wrap

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-13.6-quiz-answers.md`](../../answer-keys/week-13/session-13.6-quiz-answers.md).

---

**Q1. (Multiple choice)** Why does an eval gate need two independent conditions (an absolute floor and a max-regression check) rather than just one?

A. Two conditions are always more rigorous than one, regardless of what they check
B. A floor-only check could let a candidate that's a large regression from the champion promote if it's technically "good enough" alone; a regression-only check could let a genuinely bad candidate promote if the champion was already weak — each condition catches a failure mode the other misses
C. Regulatory requirements mandate exactly two conditions for any production gate
D. It only needs one condition; the second is redundant

---

**Q2. (Short answer)** Explain why M4's canary-plan acceptance bar can be satisfied with a documented plan and a dry run, rather than requiring a second live model version actually deployed.

---

**Q3. (Fill in the blank)** A strong demo has four timed parts: problem, architecture, __________, and one real trade-off, totaling roughly __________ minutes.

---

**Q4. (Scenario)** A capstone's status report marks "M3 cost attribution == 100%" as checked, with the evidence field left blank. Explain specifically why this fails the "done" rubric standard even though the box is checked, and what it should contain instead.

---

**Q5. (Multiple choice)** Why does a retro matter even for a capstone that "went fine," with no major incidents?

A. Retros are only useful when something has gone wrong
B. A retro captures calibration — what you now know that you didn't at the start, like which estimates were wrong and which trade-offs you'd revisit — information that's lost if never captured, regardless of whether anything technically failed
C. Retros are a formality required by the program, with no real informational value
D. A retro is only worth doing if you plan to rebuild the exact same project again

---

**Q6. (Short answer)** Describe the throughline connecting this program's DevOps-fundamentals weeks (1-9) to its AI-era weeks (10-12), using corvus-desk as the example.
