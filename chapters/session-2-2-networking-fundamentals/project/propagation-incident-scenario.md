# Scenario: The TTL That Didn't Wait

This is the same incident from Part 2 of the lesson, laid out with the specific timestamps and facts you'll need to reason through the tool's behavior for the worksheet.

## Timeline

- **Day 0, any time before the incident:** `app.example.com`'s `A` record has pointed at the old server, `198.51.100.10`, for a long time. Its published TTL is `86400` seconds (24 hours). Nobody has touched this record in over a year — it was never revisited before the migration.
- **9:00 a.m.:** An engineer updates the authoritative `A` record for `app.example.com` to point at the new server, `203.0.113.10`. The TTL on the record is left unchanged at `86400`.
- **9:05 a.m.:** The engineer runs `dig app.example.com` from their own laptop. It returns `203.0.113.10` — the new IP. They conclude the migration is complete.
- **9:30 a.m.:** The old server (`198.51.100.10`) is powered off and its instance is terminated.
- **9:45 a.m. – 11:00 a.m.:** Some users report they can reach the app fine. Others report connection failures — timeouts, not clean "connection refused" errors.
- **11:00 a.m.:** A support ticket volume spike prompts an on-call engineer to investigate.

## Facts relevant to reasoning about it

- The engineer's laptop uses a public DNS resolver that had **never cached** `app.example.com` before 9:05 a.m. — it was the first query that resolver had seen for that name in a long time, so it fetched a fresh answer directly from the authoritative server, which already had the new value.
- A large share of the affected users sit behind a corporate network whose internal recursive resolver **had cached** the old `A` record earlier that same morning, around 7:30 a.m. — well before the 9:00 a.m. change — with the full 24-hour TTL counting down from that cache time.
- The old server was fully powered off and its IP address was released back to the cloud provider's pool at 9:30 a.m. Any client still resolving `198.51.100.10` gets connection timeouts, not a clean refusal, because nothing is listening at that address at all anymore (and depending on the provider, the address may not even route to anything yet).

## What the worksheet asks you to do

Using `dns_healthcheck.py` (once you've completed the Pro-path TODOs) as your mental model — not literally running it against these fictional hosts, since they aren't real, publicly resolvable machines — reason through, and write up in `propagation-reasoning-template.md`:

1. What the tool's output would have looked like if it had been run **from the engineer's laptop** at 9:05 a.m.
2. What the tool's output would have looked like if it had been run **from the affected corporate network** at 9:45 a.m.
3. What single piece of information the tool's DNS-timing column would NOT have told the engineer, even though the tool is doing everything right — i.e., where the tool's own limits are, and what a real engineer would still need to reason about by hand.
