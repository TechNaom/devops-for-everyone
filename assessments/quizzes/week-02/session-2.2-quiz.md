# Session 2.2 Quiz: Networking Fundamentals

Six questions, mixed format. Answer from memory first — the goal is recall, not lookup.

---

**1. (Multiple choice)** A subnet is written as `10.0.4.0/24`. What does the `/24` actually tell you?

A. The subnet can hold at most 24 devices
B. The first 24 bits of the address identify the network; the remaining 8 bits identify hosts within it
C. The subnet is reserved for use only by 24 specific IP addresses
D. The subnet must be re-verified every 24 hours by the router

---

**2. (Short answer)** Explain why DNS queries default to UDP while an HTTP request runs over TCP. Your answer should mention what each protocol trades off against the other.

---

**3. (Scenario)** A team changes the `A` record for `app.example.com` at 9:00 a.m. to point at a new server, then decommissions the old server at 9:30 a.m. The old record had a TTL of 24 hours. By 11:00 a.m., some users are getting connection failures while others aren't. Explain what's actually happening, and why the engineer's own laptop showing the correct new IP didn't mean the change was "done."

---

**4. (Multiple choice)** Which statement correctly distinguishes L4 from L7 load balancing?

A. L4 is slower than L7 because it does more protocol parsing
B. L7 can route based on HTTP path or host header because it actually reads the application protocol; L4 decides using only IP and port information
C. L4 only works with UDP; L7 only works with TCP
D. There is no practical difference — L4 and L7 are marketing terms for the same mechanism

---

**5. (Short answer)** Explain, mechanically, why a load balancer health check is what actually makes a zero-downtime rolling deploy possible — not the deploy tooling itself. What would happen to a rolling deploy if health checks were removed from the picture?

---

**6. (Scenario)** A support ticket reports that `app.example.com` is completely unreachable. The on-call engineer confirms the process is running and listening on its expected port. List, in order, the next things they should check and explain why that specific order makes sense (each step should rule out something before moving to the next).

---

*Full answer key with grading guidance: [`assessments/answer-keys/week-02/session-2.2-quiz-answers.md`](../../answer-keys/week-02/session-2.2-quiz-answers.md)*
