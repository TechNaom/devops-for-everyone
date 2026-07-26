# Session 4.3 Quiz — Answer Key & Grading Guidance

---

**1. Answer: B**

Docker doesn't ask you to opt into running as root — you have to explicitly opt out of it with a `USER` instruction. This default exists for historical reasons (container tooling inherited whatever the base image's default user was, and most base images default to root), not a deliberate security choice, and it's one of the most common, avoidable misconfigurations in real deployments. A, C, and D all describe behavior Docker does not have by default.

---

**2. Grading guidance**

A strong answer identifies that containers are isolated by namespaces and cgroups (per Session 4.1) but still run on the exact same kernel as every other container and the host itself — unlike a VM, there's no hypervisor-enforced hardware boundary underneath. A "container escape" is any bug or misconfiguration that lets code inside a container's namespaces reach outside them — into another container, or the host itself, potentially as the host's root user. A typical application vulnerability is usually contained by the process boundary the OS already enforces around a single process; a vulnerability that reaches the container boundary is reaching toward a boundary that's weaker and shared with everything else on the box, so the potential blast radius is the whole host and everything on it, not just the one compromised service. Partial credit if the answer names the shared-kernel fact but doesn't connect it to why the blast radius differs from a normal app vulnerability.

---

**3. Grading guidance**

**Security benefit:** every package in a base image is attack surface whether or not the application uses it. A full `ubuntu:latest` image ships a shell, `curl`, a package manager, and dozens of utilities that don't serve the application directly but are exactly the tools an attacker would use *after* getting a foothold (downloading a second-stage payload, exploring the filesystem, escalating further). A distroless-style image with no shell and no package manager removes those tools — it doesn't prevent an initial compromise of the application itself, but it meaningfully narrows what an attacker can do with a foothold once they have one.

**Operational cost:** a distroless image is harder to debug interactively — there's no `sh` to `docker exec` into and poke around inside a running container, so the team has to rely more on external observability (logs, metrics) rather than shelling in directly. Full credit requires both the attack-surface argument and a real, specific operational cost, not just "it's smaller so it's more secure."

---

**4. Answer: B**

A vulnerability scanner inspects every installed package and its exact version inside an image — both OS-level packages from the base image and language-level dependencies baked into later layers — and checks each against known-vulnerability databases (CVE feeds and ecosystem-specific equivalents), reporting which packages have known, disclosed security issues at the installed version. A describes something a linter or Dockerfile-hardening tool might do, not a scanner. C describes runtime security monitoring, a different (and later) layer of defense. D describes image signing, a separate supply-chain mechanism covered in Part 5, not scanning.

---

**5. Grading guidance**

A strong answer connects this directly to the CI-gate philosophy from Week 3: a check that depends on a human remembering to run it manually, under deadline pressure, reliably doesn't happen at exactly the moment it matters most — the same argument this program already made for automated tests. Wiring scanning into CI, with a build-failing threshold on severity, turns "did we ship a known vulnerability" from a question someone has to remember to ask into a property the pipeline enforces by construction, the same way a failing test suite blocks a merge. A complete answer should also mention that scanning matters on a recurring schedule against images already sitting in a registry, not just at build time, since a new CVE can be disclosed against an already-built, unchanged image. Partial credit if the answer just says "so it doesn't get forgotten" without explicitly drawing the Week 3 CI-gate parallel.

---

**6. Grading guidance**

A strong answer holds the application vulnerability constant (it exists and is exploited in both cases — the switch in configuration doesn't fix the underlying code bug) and walks through what's different downstream of the exploit:

- **(a) root, outdated, unscanned:** the attacker's code execution runs as root inside the container, so nothing on the container's filesystem or process view is off-limits to that account. The full base image gives them a real shell, `curl`, and package-manager tooling to pivot further with no need to bring their own tools. Because the image was never scanned, the vulnerable dependency sat there unnoticed indefinitely, discoverable the moment anyone checked. Running with root's default capability set also puts several real container-escape techniques (which specifically require root-equivalent privilege inside the container) newly on the table.
- **(b) non-root, minimal, regularly scanned:** the same exploit still gets the attacker code execution — that part is unchanged, since the vulnerability is in the application. But there's no shell or package manager to pivot with, the account is restricted to whatever narrow access it was actually granted, and the attacker is missing the root-level privilege that many real escape techniques depend on to reach past the container boundary at all. Regular scanning also means this specific vulnerable dependency would likely have been flagged and blocked before ever reaching production.

A complete answer should explicitly state that the *initial* vulnerability isn't prevented in either case — what changes is how much the attacker can do with the foothold and whether it can reach beyond the one container. Full credit requires specifics for both scenarios, not just "(b) is more secure."
