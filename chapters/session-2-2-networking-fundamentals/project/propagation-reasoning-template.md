# Worksheet: Reasoning Through the TTL Incident with `dns_healthcheck.py`

Fill in each section. Reference `propagation-incident-scenario.md` for the timeline and facts.

---

## Section 1 — What the tool shows from the engineer's laptop (9:05 a.m.)

Describe what `dns_healthcheck.py app.example.com:443` would report if run from the engineer's laptop at 9:05 a.m. Be specific about the `DNS` column, the `DNS TIME` column, the `RESOLVED IP` column, and whether `STATUS` would show `UP` or `DOWN` — and why.

*(Your answer here.)*

## Section 2 — What the tool shows from the affected corporate network (9:45 a.m.)

Describe what the same command would report if run from a machine behind the corporate network whose resolver cached the old record at 7:30 a.m. Be specific about which columns would look *identical* to Section 1's output and which would look *different*, and explain why the DNS-related columns might look completely fine while the connectivity columns tell a different story.

*(Your answer here.)*

## Section 3 — What the tool would NOT have told the engineer

The tool reports resolution time and resolved IP accurately in both cases above. Explain what information the tool's DNS timing measurement does *not* capture, even though it's working correctly — specifically: does a fast DNS resolution time tell you anything about whether the *answer itself* is stale? What would the engineer have needed to check separately (that this tool doesn't do) to catch this specific incident *before* decommissioning the old server?

*(Your answer here.)*

## Section 4 — The fix, in tool-shaped terms

Using what the tool can and can't tell you, describe what pre-migration check(s), using `dns_healthcheck.py` or a small variant of it, would have given the team useful evidence *before* decommissioning the old server — e.g., what would you want the tool to check across multiple vantage points, and what would "safe to decommission" actually look like in the tool's output?

*(Your answer here.)*
