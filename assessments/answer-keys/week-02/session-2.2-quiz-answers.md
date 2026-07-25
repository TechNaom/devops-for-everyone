# Session 2.2 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

CIDR notation describes a routing boundary, not a device count or a re-verification schedule. `/24` means the first 24 bits are the fixed network portion, leaving 8 bits (256 addresses, minus a few reserved by convention) for hosts inside that subnet. If a learner picks A, check whether they're thinking of a maximum host count rather than a bit-boundary — worth clarifying that the *number* of usable hosts is a downstream consequence of the bit count, not what the notation itself means.

---

**2. Grading guidance**

A strong answer names the actual trade-off: TCP requires a three-way handshake before any data moves, which guarantees ordered, reliable delivery but adds a small amount of latency and per-connection overhead; UDP sends a packet immediately with no handshake and no delivery guarantee, trading reliability for speed and lower overhead. DNS queries are small and need to be fast, and a lost query can simply be retried cheaply, so UDP's trade-off favors DNS; an HTTP response (or a database connection) is exactly the kind of multi-packet, order-sensitive exchange where TCP's guarantees are worth the small extra cost. Partial credit if only one side of the trade-off (e.g., "UDP is faster") is mentioned without explaining what's given up to get it.

---

**3. Grading guidance**

A strong answer identifies that DNS resolvers around the internet had already cached the *old* `A` record, some as recently as just before 9:00 a.m., with up to 24 hours left on that cached copy's TTL — and those resolvers are correctly, faithfully still serving the old IP address until their cached copy expires, per the DNS specification. This is not a DNS failure; DNS is behaving exactly as designed. The engineer's own laptop had likely never cached the old record recently (or had an empty cache), so it got a fresh answer from the authoritative server immediately — which is why their local check looked "done" while a meaningful share of the broader user base, sitting behind resolvers with a still-valid cached answer, could not reach the (now decommissioned) old server. The fix for next time: lower the TTL well in advance of a planned cutover, wait out the *old*, longer TTL first, then make the change and only decommission the old server after confirming (via monitoring) that traffic has actually moved. Partial credit if the answer identifies caching as the cause but doesn't explain why the engineer's own check was misleading.

---

**4. Answer: B**

L4 load balancing decides purely on IP and port — it doesn't parse the application protocol at all, which is actually why it tends to be *faster*, not slower, than L7 (the opposite of A). L7 terminates and reads the application protocol (typically HTTP), which is what enables path- or host-header-based routing and much richer health checks (an actual HTTP request/response, not just a TCP connect). C is wrong — L4/L7 is about which OSI layer the decision is made at, not a TCP/UDP split. D is wrong — the distinction has real, practical consequences for what routing decisions are even possible.

---

**5. Grading guidance**

A strong answer explains the actual mechanism: during a rolling deploy, each backend is taken out of the load balancer's rotation, updated, and only returned to rotation once its health check starts passing again — the load balancer simply never routes live traffic to an instance that is currently failing its health check, whether that's because it's mid-restart, still booting, or broken. The "zero-downtime" property isn't something the deploy tool manufactures directly; it's a side effect of the load balancer's own continuous health-checking loop refusing to send traffic anywhere unhealthy. Without health checks, a rolling deploy has no way to know an instance isn't ready yet — the load balancer would keep sending a share of traffic to instances that are actively restarting, dropping connections, or serving a broken new version, turning a rolling deploy into a rolling outage. Partial credit if the answer says "health checks catch bad deploys" without explaining the specific in-rotation/out-of-rotation mechanism that makes it true.

---

**6. Grading guidance — look for this order, with reasoning for each step:**

1. **DNS resolution** — check what the name actually resolves to right now, from outside the affected network; if it's wrong or stale, nothing downstream matters yet.
2. **Routing to the resolved IP** — confirm a network path exists to that address/port at all (a TCP connect attempt is more informative than ping, since ICMP is often blocked); rules out a missing route or a subnet with no path out.
3. **Load balancer health-check status** — check whether the load balancer considers any backends healthy; if all backends are unhealthy, nothing else matters, since the load balancer has nowhere to send traffic regardless of DNS or routing correctness.
4. **Firewall / security group rules** — check both directions (client → load balancer, and load balancer → backend) since these are separate rules and it's common for only one to be correct.
5. **The service itself** — only once all of the above are confirmed correct does it make sense to look at application logs, slow queries, or unhandled exceptions.

Full credit requires the correct order and a reason for the ordering (each step ruling out an entire category of cause before moving to the next, cheapest-to-check-first). Partial credit if the five checks are all named but the reasoning for the specific order is missing or the order is scrambled (e.g., jumping to application logs before confirming DNS/routing/health-check/firewall).
