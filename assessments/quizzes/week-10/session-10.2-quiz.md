# Session 10.2 Quiz: Instrumenting a Service

Six questions, mixed format. Answer from memory first, then check against the
answer key: [`session-10.2-quiz-answers.md`](../../answer-keys/week-10/session-10.2-quiz-answers.md).

---

**Q1. (Multiple choice)** What does structured logging actually buy a team over unstructured free-text log lines?

A. Structured logs are shorter, so they cost less to store
B. Structured logs use named, consistent fields, so any field is independently queryable and aggregable without fragile string parsing
C. Structured logs don't need timestamps
D. Structured logs remove the need for metrics entirely

---

**Q2. (Short answer)** Explain what a request ID is and why it's the specific mechanism that makes Session 10.1's "metrics point you to a trace, a trace points you to logs" debugging flow actually work in practice.

---

**Q3. (Fill in the blank)** The four golden signals are latency, __________, errors, and __________ — the minimum metric set a service should emit, per the Google SRE framework.

---

**Q4. (Scenario)** A service measures each request as one lump "total request duration" timer, even though each request does a cache check, a database query, and an LLM call. A specific request took 3.1 seconds. Explain why this single measurement is insufficient for debugging, and what change to the service's instrumentation would fix it.

---

**Q5. (Multiple choice)** Why shouldn't a team simply add a fine-grained span or log line to every single function call and loop iteration in a service?

A. It's technically impossible to have more than a handful of spans per request
B. Instrumentation has real cost — storage volume and a latency/CPU tax on every request — so what's worth measuring is a judgment call, not a maximize-everything checklist
C. Extra spans always make traces easier to read, so there's no real downside
D. Logging frameworks reject more than a fixed number of fields per line

---

**Q6. (Short answer)** Why does an LLM API call need its own dedicated span type, capturing more than just duration and success/failure, rather than being logged the same way as a typical database call?
