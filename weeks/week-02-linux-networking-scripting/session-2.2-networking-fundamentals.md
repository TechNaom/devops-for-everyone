# Session 2.2: Networking Fundamentals

**Week:** 2 — Linux, Networking & Scripting for DevOps
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

Every "the service is down" page eventually turns into a networking question, whether or not the on-call engineer holding it thinks of it that way. "Is the process running" is the easy 20% of the investigation. The other 80% — can traffic actually get from a user's browser to that process, through DNS, through a load balancer, through a firewall rule, onto the right port — is where most real incidents actually live, and it's the part most developers were never taught to reason about, because application code mostly hides it.

This chapter is not an OSI-model recitation. It's the subset of TCP/IP, DNS, and load-balancing knowledge that actually shows up in an on-call rotation: enough IP and subnet literacy to read a VPC diagram in Week 7 and Week 9 without flinching, enough TCP-vs-UDP intuition to know why a load balancer health check behaves differently from a DNS query, and enough DNS and load-balancer mechanics to debug "it's up, but nobody can reach it" — the single most common shape of networking incident you will personally carry a pager for.

---

## Part 1: TCP/IP Fundamentals from an Ops Lens

### The layers that actually matter day to day

The full OSI model has seven layers; day-to-day ops work really lives in three of them. The **network layer** (IP) gets a packet from one machine to another across networks, using addresses. The **transport layer** (TCP or UDP) gets that data reliably (or not) from one *process* on a machine to another, using ports. The **application layer** is whatever protocol your service actually speaks — HTTP, gRPC, DNS itself. Almost every "why can't this reach that" investigation is really the question: at which of these three layers did the packet stop getting where it was going?

### IP addressing and subnets, just enough to reason about a VPC later

An IPv4 address like `10.0.4.17` is a 32-bit number, conventionally written as four decimal octets. What matters operationally is the **subnet mask** (or its shorthand, CIDR notation — `/24`, `/16`, and so on), because that's what determines which addresses can talk to each other directly versus needing a router in between. `10.0.4.17/24` means the first 24 bits (`10.0.4`) identify the network, and the remaining 8 bits identify the host within it — giving that subnet 256 addresses (`10.0.4.0` through `10.0.4.255`), minus a handful reserved by convention (the network address, the broadcast address, and usually the gateway).

**What is... a private IP range?**
Blocks of addresses (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) reserved by RFC 1918 for use inside private networks — they're never routable on the public internet, which is exactly why cloud VPCs are built on top of them. When you design a VPC in Week 7 with public and private subnets, you're really just deciding which CIDR ranges get a route to the internet gateway and which don't. A `/24` subnet holding your database tier with no route out is a deliberate networking decision, not an oversight — nothing on the public internet can reach it directly even if a security group rule is misconfigured, because there's no path at the IP-routing layer at all. That's defense in depth: the firewall rule is one layer, but the subnet's routing table is a layer underneath it that fails safe even if the rule is wrong.

Smaller subnets (`/28`, sixteen addresses) get used for tightly scoped things like a load balancer's own network interfaces; larger ones (`/20`, 4,096 addresses) get used for application tiers expected to scale out. The exact math (how many host bits give you how many usable addresses) is a Week 7/9 topic — for now, the important intuition is: a subnet is a routing boundary, and "which subnet is this thing in" is one of the first three questions to ask when something can't reach something else.

### TCP vs. UDP, and why a load balancer cares

TCP and UDP are both transport-layer protocols, and the difference between them is not a trivia detail — it directly shapes how you design a service.

**TCP** is connection-oriented: before any data moves, the two ends perform a **three-way handshake** (SYN, SYN-ACK, ACK) to agree the connection exists, and from then on TCP guarantees delivery, order, and retransmission of lost packets. That reliability costs a small amount of latency and overhead per connection, but it's why HTTP, database connections, and SSH all run over TCP — losing or reordering a chunk of an HTTP response silently would be far worse than the cost of guaranteeing it doesn't happen.

**UDP** is connectionless: a packet is sent with no handshake and no guarantee it arrives, arrives once, or arrives in order. That sounds strictly worse until you notice what it buys back: lower latency and lower overhead, because there's no connection state to maintain and no retransmission machinery slowing things down. DNS queries run over UDP by default specifically because of this trade-off — a DNS lookup is small, needs to be fast, and if a reply is lost, the client just retries the whole query a moment later, which is cheaper than TCP's connection setup for a message that's often a single small packet. (DNS does fall back to TCP for large responses, like zone transfers or responses exceeding the traditional 512-byte UDP limit — but the common case, "what's the A record for this name," is UDP.)

This is exactly why a load balancer's **health check** and a **DNS query** behave so differently under stress. A health check is usually a small TCP connection attempt (or a full HTTP request) run on a short, strict interval specifically *because* TCP's handshake gives you an unambiguous signal — either the three-way handshake completes and the backend is reachable, or it doesn't and the backend is marked unhealthy. A DNS query over UDP has no such handshake to fail cleanly; a lost UDP packet just times out, and the resolver has to guess whether that meant "no answer" or "the answer got lost in transit," which is part of why DNS problems feel murkier to debug than a load balancer marking a backend down.

### Ports, and the failure mode named after them

A port is a 16-bit number (0–65535) that lets a single IP address host many independent conversations at once — port 443 for HTTPS, 22 for SSH, 5432 for a default Postgres install, and so on. A process "listens" on a port by binding a socket to it; nothing can reach that service unless something is actively listening on the expected port on the expected interface.

**What is... the "service is up but nothing can reach it" pattern?**
This is the single most common false alarm in an on-call rotation, and it happens because "the process is running" and "the process is reachable" are checked by completely different mechanisms. A process can be alive, healthy, and listening correctly on `127.0.0.1:8080` (localhost only) while nothing external can reach it, because it never bound to the interface that faces the network. It can be listening correctly on the right interface and port, and still be unreachable because a security group or firewall rule blocks that port from the caller's IP range. It can pass both of those checks and still be unreachable because a load balancer or router simply has no route configured to that subnet at all. "Up" is a process-level fact; "reachable" is a chain of independent facts about interfaces, ports, firewall rules, and routes, and a failure at any single link in that chain produces the identical symptom from the user's side — nothing happens.

**Quick recap — Part 1**
- IP addressing and subnets (CIDR notation) define routing boundaries — which addresses can reach each other directly, and which need a router or gateway in between.
- TCP trades a small handshake cost for guaranteed, ordered delivery; UDP skips the handshake for speed, accepting that packets can be lost or reordered — which is exactly why DNS defaults to UDP and load-balancer health checks lean on TCP's unambiguous connect/fail signal.
- A port is what lets one IP host many independent services; "the process is up" and "the service is reachable" are different claims, checked at different layers, and almost never fail for the same reason.

---

## Part 2: DNS — How Resolution Actually Works

### The recursive lookup chain

DNS translates a human-readable name (`app.example.com`) into the IP address a client actually needs to open a connection to. That translation is not a single lookup — it's a chain, and understanding the chain is what makes "why isn't my DNS change showing up yet" answerable instead of mysterious.

When your laptop resolves `app.example.com`, it typically asks a **recursive resolver** (your ISP's, your company's internal DNS server, or a public one like `8.8.8.8` or `1.1.1.1`) to do the work on its behalf. That resolver, if it doesn't already have the answer cached, walks the hierarchy: it asks a **root server** (there are 13 logical root server addresses, anycast across many physical machines) which server is authoritative for `.com`; it asks that **TLD server** which server is authoritative for `example.com`; and it finally asks that **authoritative name server** for the actual `A` record of `app.example.com`. The recursive resolver caches the answer for a period of time and hands it back to your laptop, which also caches it locally, typically for a shorter time or until the OS/browser flushes its cache.

### TTLs, and why "it's not propagating" is really a caching problem

Every DNS record is published with a **TTL** (time to live), in seconds, telling every resolver and client that caches it how long they're allowed to keep using that cached answer before asking again. This is the single most important operational fact about DNS: a DNS "change" doesn't push anywhere. It sits at the authoritative server, and every resolver that already has the old answer cached keeps serving that old answer, correctly, until its cached copy's TTL expires — there is no mechanism to reach into a resolver somewhere on the internet and tell it to drop a cached record early.

**What is... a TTL, concretely?**
If `app.example.com`'s `A` record was published with a TTL of 3600 (one hour), and you change the record's value at 2:00 p.m., any resolver that looked up that record at 1:50 p.m. is entitled to keep serving the old value until roughly 2:50 p.m., even though the authoritative record already changed at 2:00 p.m. This is exactly why "it's not propagating yet" is technically a misleading phrase — nothing is propagating in the sense of actively spreading; old answers are simply still valid, by design, until they expire from wherever they were cached. The practical fix, when you know a change is coming (a migration, a decommission), is to lower the TTL well in advance — hours or a day before the change, not five minutes before — so that by the time you actually flip the record, the short TTL has already flushed out and replaced the long-lived cached copies across the internet.

### Record types, with one concrete example

- **A record** — maps a name directly to an IPv4 address. `app.example.com A 203.0.113.10` says "this name is this IPv4 address, full stop."
- **CNAME record** — maps a name to *another name*, which then gets resolved itself. `www.example.com CNAME app.example.com` says "look up `app.example.com` instead, and use whatever it resolves to" — commonly used so that a managed load balancer or CDN's ever-changing IP address only has to be tracked in one place (the target's own record), while everything pointing at it uses a stable name.
- **TXT record** — an arbitrary text value attached to a name, used for things that aren't addresses at all: domain-ownership verification (proving you control a domain to a third-party service), and SPF/DKIM records that tell receiving mail servers which servers are allowed to send email on your domain's behalf, as an anti-spoofing measure.

### A realistic DNS production incident

A team plans to decommission an old application server and cut over `app.example.com` to a new one. The old server's `A` record has a TTL of 24 hours — never touched since the service launched, because nobody had a reason to think about it. Someone updates the record to point at the new server's IP at 9:00 a.m. and, satisfied `dig app.example.com` from their own laptop now shows the new IP, tells the team the migration is done and decommissions the old server at 9:30 a.m.

By 11:00 a.m., support tickets start arriving: some fraction of users are getting connection failures. The engineer's own laptop had a fresh, empty DNS cache and got the new answer instantly from the authoritative server — that's why their own check looked clean. But a meaningful share of the user base sits behind corporate or ISP recursive resolvers that had cached the *old* `A` record earlier that morning, with roughly 24 hours left on its TTL, and those resolvers are correctly, faithfully still serving an IP address that no longer has anything listening on it. The incident isn't a DNS failure at all — DNS worked exactly as specified. The actual mistake was decommissioning the old server before the *old* record's full TTL window had elapsed since the change. The fix, and the lesson for next time: drop the TTL to something short (60–300 seconds) a day or more *before* a planned cutover, wait out the old, longer TTL first, make the change, and only decommission the old server after the new short TTL's own window has fully elapsed with monitoring confirming traffic has moved.

**Quick recap — Part 2**
- Resolution is a chain — recursive resolver → root → TLD → authoritative server — with caching at multiple points along the way, not a single lookup.
- A TTL controls how long a cached answer stays valid; "propagation delay" is really just old, still-valid cached answers being served correctly until they expire.
- A, CNAME, and TXT records serve distinct purposes: direct address, alias-to-another-name, and arbitrary text (ownership verification, anti-spoofing).
- The real production risk isn't changing a DNS record — it's changing what the record points to *before* accounting for how long old answers can still legitimately be cached elsewhere.

---

## Part 3: Load Balancers — Distribution, Health Checks, and Zero-Downtime Deploys

### What a load balancer actually does

A load balancer sits in front of a pool of backend servers and does two jobs at once: it **distributes** incoming traffic across that pool (by round robin, least-connections, or another algorithm), and it continuously **health-checks** each backend so it only sends traffic to ones that are actually able to serve it. Distribution without health checking is just a traffic splitter that happily keeps sending a fifth of your traffic to a dead server; health checking is what makes a load balancer an actual reliability mechanism rather than a naive traffic multiplexer.

### L4 vs. L7 load balancing

An **L4 (transport-layer) load balancer** makes its routing decision using only IP and port information — it doesn't parse or understand the application protocol at all, which makes it fast and protocol-agnostic, but limited to decisions like "which backend gets this TCP connection." An **L7 (application-layer) load balancer** actually terminates and reads the application protocol — HTTP, typically — which means it can route based on the request's path, host header, or cookies (`/api/*` to one backend pool, `/static/*` to another), and can perform much more meaningful health checks, since it can send an actual HTTP request and inspect the response, not just check whether a TCP connection opens.

### Health checks are what make zero-downtime deploys possible

**What is... a load balancer health check?**
A small, repeated probe — a TCP connection attempt, or an HTTP request to a defined path like `/healthz` expecting a `200` response — that the load balancer runs against every backend on a short interval (often every few seconds), with a small number of consecutive failures required before it marks a backend "unhealthy" and a small number of consecutive successes required before it marks a recovering backend "healthy" again. That threshold behavior (not flipping state on a single blip) exists specifically to avoid flapping a backend in and out of rotation over one slow response.

This mechanism is the actual engine behind a zero-downtime rolling deploy, not any special magic in the deploy tooling itself. During a rolling deploy, each backend gets taken out of rotation, updated, restarted, and only put back once its health check starts passing again — the load balancer simply never sends live traffic to an instance that's mid-restart or still booting, because that instance is failing its health check the entire time. Remove the health check from the picture, and a rolling deploy becomes a rolling outage: the load balancer would keep sending a share of traffic to backends that are actively restarting and dropping connections.

### A worked example: a health check catching a bad deploy before it reaches users

A team deploys a new version of a service behind a load balancer fronting four backend instances. The rollout is done one instance at a time: take instance 1 out of rotation, deploy the new version, wait for its health check to pass, put it back, move to instance 2. Instance 1 comes back up, the process starts, and it begins listening on its port — but the new version has a bug in its startup sequence that fails to establish its database connection pool, so its `/healthz` endpoint (which checks database connectivity, not just "is the process alive") starts returning `503`. The load balancer's health check hits `/healthz`, sees `503` instead of `200`, and never returns instance 1 to rotation. Instances 2 through 4 are still running the old, working version and continue serving 100% of production traffic, untouched. The deploy pipeline itself — watching for the health check to go green within some timeout — sees instance 1 never come healthy, halts the rollout, and pages the team, instead of continuing on to break instances 2 through 4 as well. Nobody outside the deploy pipeline notices anything happened. That's the entire value proposition of health-check-gated rolling deploys in one incident: the bad version existed in production for the length of one restart cycle, on one out of four instances, and served exactly zero real user requests.

**Quick recap — Part 3**
- A load balancer distributes traffic and continuously health-checks backends; the health-check half is what turns it into a reliability mechanism rather than a naive splitter.
- L4 load balancing decides by IP/port only; L7 actually reads the application protocol, enabling path/host-based routing and much more meaningful health checks.
- Health checks — not the deploy tool — are the actual mechanism that keeps a rolling deploy from ever sending live traffic to a broken, mid-restart instance.

---

## Part 4: A Worked Scenario — "It's Up, But Nobody Can Reach It"

This is the exact chain a real on-call engineer walks, in roughly this order, because each step is cheaper and faster to check than the next, and each one rules out an entire category of cause.

A support ticket says users can't reach `app.example.com`. The engineer confirms the process is running and listening (`ps`, `systemctl status`, `ss -tlnp` all look fine) — which, per Part 1, tells you almost nothing about reachability on its own. The actual debugging path:

1. **DNS resolution.** `dig app.example.com` (or `nslookup`) from outside the affected network. Does it resolve at all? Does it resolve to the IP you expect — the load balancer's IP — or to something stale, like a decommissioned server's old address (Part 2's incident)? If DNS is returning the wrong answer, nothing downstream matters yet; fix or wait out the DNS layer first.
2. **Routing to that IP.** Assuming DNS resolves correctly, can a packet actually get there? A basic reachability check (a TCP connection attempt to the resolved IP and port, since ICMP/ping is frequently blocked and proves less than an actual port check) tells you whether the network path exists at all — this is where a subnet with no route to the internet gateway (Part 1) or a misconfigured route table would show up.
3. **Load balancer health-check status.** If the network path to the load balancer is fine, check the load balancer's own view of its backend pool. Are any backends marked healthy? If all backends are unhealthy, the load balancer has nothing to send traffic to regardless of how correct DNS and routing are — this is often the fastest single check to actually explain a total outage, since most load balancer dashboards show backend health directly.
4. **Firewall / security group rules.** If backends show healthy to the load balancer but external clients still can't connect, check whether a security group or firewall rule allows traffic from the load balancer to the backend, and separately whether it allows traffic from the actual client population to the load balancer itself — these are two different rules, and it's common for one to be correct and the other to have been missed in a recent change.
5. **The service itself.** Only once DNS, routing, load-balancer health, and firewall rules are all confirmed correct does it make sense to dig into application-level logs — a slow query, an exhausted connection pool, an unhandled exception on a specific code path. Starting here first, before ruling out the four layers above it, is the single most common way an on-call investigation wastes its first twenty minutes.

Notice the ordering isn't arbitrary: it moves from "does the request even find the right place" (DNS) to "can it physically get there" (routing) to "is anything willing to accept it" (load balancer health) to "is it specifically allowed to" (firewall) to "does the code actually work" (application) — each layer gating the ones below it, and each one quick enough to check in under a minute once you know to look.

**Quick recap — Part 4**
- The debugging order is DNS resolution → routing → load balancer health-check status → firewall/security group rules → the application itself, because each layer gates the ones beneath it and rules out an entire category of cause cheaply.
- "The process is running" only rules out the very last link in that chain — it's rarely where a real unreachability incident turns out to live.

---

## Points to Remember

- **IP addressing and subnets (CIDR notation) define routing boundaries** — which addresses can reach each other directly and which need a gateway — the exact literacy needed to read a VPC design in Week 7/9.
- **TCP trades a handshake for guaranteed, ordered delivery; UDP skips it for speed** — which is why DNS defaults to UDP and load-balancer health checks lean on TCP's unambiguous connect/fail signal.
- **"The process is up" and "the service is reachable" are different claims** checked at different layers (interface binding, port, firewall, routing) — a failure at any one link produces the identical symptom to a user.
- **DNS resolution is a cached chain**, not a single lookup, and a **TTL** is what actually controls how long a stale answer keeps being served after a record changes — "it's not propagating" almost always means "old cached answers haven't expired yet."
- **A, CNAME, and TXT records serve distinct purposes**: direct address, alias-to-another-name, and arbitrary text (ownership verification, anti-spoofing).
- **Load balancer health checks are the actual mechanism behind zero-downtime deploys** — not special deploy-tool magic — because a load balancer simply never routes live traffic to a backend that's failing its health check.
- **The real on-call debugging order for "it's up but unreachable"** is DNS → routing → load-balancer health → firewall/security group → the application itself, because each layer gates the ones below it.

---

## Quick Check: Fill in the Blanks

1. The notation `/24` in `10.0.4.0/24` is called __________ notation, and it describes how many bits of the address identify the network.
2. DNS queries default to the __________ transport protocol rather than TCP, because the small overhead of TCP's handshake isn't worth it for a small, fast lookup.
3. A __________ controls how long a resolver or client is allowed to keep serving a cached DNS answer before it's required to look it up again.
4. A __________ record maps one DNS name to another name, which is then resolved itself — commonly used to point a stable name at a CDN or load balancer's ever-changing address.
5. An L__________ load balancer actually reads the application protocol (like HTTP), enabling routing decisions based on path or host header, unlike a purely IP/port-based one.
6. The mechanism that lets a rolling deploy avoid ever sending live traffic to a mid-restart backend is the load balancer's __________ check.

**Answers:** 1. CIDR — 2. UDP — 3. TTL — 4. CNAME — 5. L7 — 6. health

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-02/session-2.2-quiz.md`](../../assessments/quizzes/week-02/session-2.2-quiz.md) · Answer key: [`assessments/answer-keys/week-02/session-2.2-quiz-answers.md`](../../assessments/answer-keys/week-02/session-2.2-quiz-answers.md)

Interview-style questions for this topic:

1. *"A colleague says 'the service is up, I can see the process running' but users still can't reach it. Walk me through how you'd actually debug that."*
2. *"Explain why DNS defaults to UDP while most application traffic runs over TCP, in terms an engineer who's never thought about it would understand."*
3. *"A DNS record was just changed to point at a new server, and the old server was decommissioned an hour later. What could go wrong, and why?"*
4. *"What's the actual difference between L4 and L7 load balancing, and why would you pick one over the other?"*
5. *"How does a load balancer health check make a zero-downtime deploy possible? What would break without it?"*

---

## Core path — guided activity

**Connectivity Health-Check Tool.** You'll write a small Python script, using only the standard library, that takes a list of `host:port` targets and reports which are reachable — a genuinely useful diagnostic that mirrors the "can I even get a TCP connection to this thing" step of the debugging chain in Part 4. Full instructions: [`codebase/exercises/week-02/session-2.2/`](../../codebase/exercises/week-02/session-2.2/).

## Pro path — extended challenge

You'll extend the health-check tool to also perform DNS resolution for each target (measuring and reporting resolution time), then use the extended tool to reason through what it would have shown, step by step, during the DNS-propagation incident from Part 2 — connecting the tool you just built directly back to a realistic production scenario.

## What's next

Session 2.3 — **Shell Scripting for Automation** — moves from reasoning about networking to writing Bash patterns that don't quietly break in production, building the automation habits the rest of Week 2 leans on.
