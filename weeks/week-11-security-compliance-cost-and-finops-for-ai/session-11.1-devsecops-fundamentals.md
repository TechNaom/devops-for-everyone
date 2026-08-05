# Session 11.1: DevSecOps Fundamentals

**Week:** 11 — Security, Compliance, Cost & FinOps for AI
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~20–25 minutes

---

## Why this chapter exists

Every week so far has treated security as something that happens somewhere else — a container hardened in Week 4, a cluster locked down in Weeks 5–6, a pipeline that deploys code in Weeks 3 and 8. "DevSecOps" is the umbrella term for folding security into that same pipeline instead of bolting it on afterward, and like "CI/CD," it gets said so often as a single buzzword that most people can't answer what it concretely changes about a pull request. This chapter draws the line precisely, because the rest of Week 11 — secrets (11.2), supply chain (11.3), prompt injection (11.4) — assumes you already understand *why* shift-left security exists and, more importantly, the specific, well-documented way teams get it wrong: by shifting all the pain left along with the checks, dumping unowned, unfiltered noise onto every developer with no triage path and no actionable guidance. That failure mode is not hypothetical — it is the default outcome of turning on a scanner with no policy behind it, and this chapter's worked example shows exactly what it costs and exactly what fixes it.

---

## Part 1: What DevSecOps Actually Means, Beyond the Buzzword

### The definition that survives contact with a real pipeline

**DevSecOps** means treating security checks as a continuous, automated part of the software delivery lifecycle — evaluated on every commit and every pull request, the same way tests and linting already are — instead of a separate review gate that happens once, late, right before a release. The "shift left" in "shift-left security" refers to *when* in the lifecycle a check happens: left means earlier — in the editor, in CI, in code review — rather than right, meaning after the code is already built, deployed, or in front of a penetration tester weeks after the fact. A SQL injection caught by a static analyzer in a pull request costs a few minutes to fix. The same bug caught by a penetration test three weeks after release costs a hotfix, an incident review, and possibly a disclosure conversation with customers. The lifecycle position of a check is not a stylistic detail — it is the entire economic argument for DevSecOps.

<div class="what-is">
<span class="label">What is... DevSecOps, precisely?</span>
DevSecOps is the practice of embedding security tooling and security ownership directly into the existing CI/CD pipeline and development workflow, so that security checks run automatically alongside tests on every change, and security responsibility is distributed across engineering teams rather than concentrated entirely in a separate security team that reviews work after the fact. It is not a product you buy or a scanner you install — a scanner is one input to DevSecOps, not the practice itself, which is exactly the distinction Part 3 of this chapter turns on.
</div>

### Why "add a scanner" is not the same thing as "doing DevSecOps"

The buzzword version of DevSecOps collapses to "we added Semgrep to CI" or "we turned on Dependabot" — and stops there. That's necessary but nowhere near sufficient, for a reason this chapter spends its middle two parts on: a scanner produces findings, and a finding is not automatically actionable, correctly triaged, or owned by anyone. An organization can have every scanner category running — static analysis, dependency scanning, secret scanning — and still not be practicing DevSecOps in any meaningful sense, if those scanners' output is either ignored, or blocks merges indiscriminately with no path to resolution. The tooling is the easy 20%; deciding what should block a merge, what should just inform a developer, and who owns triaging the difference is the actual discipline, and it's the part most "DevSecOps rollouts" skip.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>DevSecOps means running security checks continuously, on every commit and PR, instead of as a separate late-stage review — "shift left" refers to moving checks earlier in the lifecycle, where a fix is minutes of work instead of a hotfix and incident review.</li>
<li>DevSecOps is a practice — embedded tooling plus distributed ownership — not a product; installing a scanner is one input to it, not the practice itself.</li>
<li>Turning on scanners without deciding what should block, what should just inform, and who triages the difference is not yet DevSecOps — it's the easy first step, and skipping the rest is exactly how shift-left goes wrong.</li>
</ul>
</div>

---

## Part 2: Shifting Left — What Automated Gates Actually Catch

### Three categories of automated check, each answering a different question

Just as Session 10.1 drew a precise line between metrics, logs, and traces, shift-left security tooling breaks into three categories that each catch a structurally different class of problem, and none of them substitutes for another:

**SAST (Static Application Security Testing)** — tools like Semgrep or Snyk Code — scan your *own source code* for known-dangerous patterns: string-formatted SQL queries, `eval()` on user-controlled input, `subprocess` calls with `shell=True`, weak hashing algorithms like MD5 used for anything security-sensitive. SAST answers "does this code, as written, contain a pattern known to be exploitable?" It runs against code you wrote, and it runs fast enough to fit inside a PR check — seconds to low minutes for most repos.

**SCA (Software Composition Analysis) / dependency scanning** — tools like Trivy, Dependabot, Renovate, or Snyk Open Source — scan your *dependencies*, not your code, against databases of known vulnerabilities (CVEs). SCA answers "does anything I depend on have a publicly known, already-disclosed vulnerability?" This is a different question from SAST's: your own code can be perfectly written and still ship a critical vulnerability, because that vulnerability lives three levels deep in a transitive dependency you never directly imported.

**Secret scanning** — tools like Gitleaks or TruffleHog — scan for *credentials accidentally committed to git*: API keys, database passwords, private keys, cloud provider access tokens, matched against known key formats and entropy heuristics. Secret scanning answers a third, structurally different question: "is there a live credential sitting in this repository's history right now?" This is not a code-quality question or a dependency-freshness question — it's closer to a fire alarm, and Session 11.2 is built entirely around why it needs to be treated differently from the other two.

<div class="what-is">
<span class="label">What is... the difference between a "blocking" and an "advisory" check, precisely?</span>
A blocking check fails the CI pipeline and prevents the pull request from merging until it's resolved — a hard gate. An advisory check runs the same scanner but only posts a comment, an annotation, or a non-blocking status; the PR can still merge with the finding unresolved. Both are "shift-left security" — the check still runs on every PR, still surfaces the finding early — but they carry very different costs when the finding turns out to be a false positive or genuinely low-priority: a blocking false positive stops shipped work; an advisory false positive costs a moment of a developer's attention. Part 4 of this chapter is entirely about deciding, deliberately, which findings deserve which treatment.
</div>

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">three-checks-three-questions.txt</span>
</div>
<pre><code>SAST (Semgrep, Snyk Code)         -> "does MY code match a known-dangerous pattern?"
SCA  (Trivy, Dependabot, Renovate) -> "does anything I DEPEND ON have a known CVE?"
Secret scanning (Gitleaks, TruffleHog) -> "is a LIVE CREDENTIAL sitting in this repo right now?"

Same shift-left principle (run on every PR, catch it before merge) --
three structurally different questions, three different tools, and --
as Part 4 covers -- three different answers to "should this block?"</code></pre>
</div>

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>SAST scans your own source code for known-dangerous patterns (injection, unsafe eval, weak crypto) — it answers whether code you wrote matches something known to be exploitable.</li>
<li>SCA / dependency scanning checks your dependencies against public CVE databases — a different question, because your own code can be flawless while a transitive dependency ships a disclosed vulnerability.</li>
<li>Secret scanning finds credentials accidentally committed to git history — a third, more urgent question ("is something live and exploitable right now"), which is why Session 11.2 treats it as a distinct category, not a SAST variant.</li>
</ul>
</div>

---

## Part 3: The Failure Mode — When Shift-Left Just Shifts the Pain

### What "done badly" concretely looks like

Everything in Part 2 is necessary. None of it is sufficient to avoid the most common and best-documented way shift-left security fails: turning every scanner on in full blocking mode, on day one, against an existing codebase, with no curation and no ownership plan. The predictable result isn't better security — it's alert fatigue, merge friction with no actionable path through it, and developers quietly routing around the tooling instead of fixing anything, because the tooling gave them no way to tell a real problem from noise.

<div class="real-world">
<span class="label">brightpay-checkout: from 340 blocking findings to a 6-hour merge queue</span>
A payments company, brightpay, enables Semgrep's full default ruleset — over 2,000 rules — in blocking mode against `checkout-api`, a 60,000-line, five-year-old service, on a Monday morning. The scan surfaces 340 findings across the whole repository, not just new code, and every one of them is configured to block merge on any PR that touches the flagged file — even if the PR never goes near the flagged line. Median time-to-merge for `checkout-api` PRs, previously about 40 minutes (build, test, review), balloons past 6 hours within the first week, because nearly every PR touches at least one file somewhere in a five-year-old codebase that already has a finding attached to it.<br><br>
Developers do exactly what you'd predict: they don't fix 340 findings in a week, they route around the gate. Inline suppression comments (<code>// nosemgrep</code>) go from a baseline of about 2 per week to 47 per week within a month — a strong, measurable signal that people are silencing the tool, not engaging with it. The three-person security team, meant to review override requests, is buried: the backlog of open override requests hits 190 by week six, with an average time-to-triage of 4 days. Manual review of a sample of those 340 original findings finds that 94% are either false positives (a hardcoded key in a test fixture with no production credential value, a <code>subprocess</code> call flagged for command injection in a script that takes no external input) or pre-existing, already-accepted risk nobody had gotten around to fixing — not genuinely new, actionable problems.<br><br>
Nothing about this made `checkout-api` more secure. It made every PR slower, taught the team that the scanner's default answer is "ignore it," and buried the security team in triage volume instead of freeing them to look at the findings that actually mattered.
</div>

### Naming the specific failure modes, not just the outcome

Three distinct things went wrong in that story, and each has a specific fix, which is exactly what Part 4 covers: **alert fatigue** — 2,000 rules at default sensitivity produce far more noise than signal in any codebase old enough to have technical debt, and noise at that volume trains people to stop reading, not to triage more carefully. **Ownership dumped entirely on developers** — the security team wrote the policy (turn everything on, block everything) but gave developers zero support triaging what came out of it; a security team that hands over a blocking gate with no curation and no escalation path has shifted the *pain* left without shifting any of the *capability* to handle it. **Blocking without actionable guidance** — a finding that blocks a merge but doesn't say what specifically to change, or whether it's even exploitable in this context, teaches developers that the fastest path through the gate is suppression, not remediation.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>Turning on a full default ruleset in blocking mode against an existing codebase, with no curation, is the default and predictable way shift-left security fails — not a rare misconfiguration.</li>
<li>brightpay-checkout's numbers show the mechanism concretely: 340 blocking findings, median merge time up from 40 minutes to 6+ hours, suppression comments up from 2/week to 47/week, a 190-item override backlog with 4-day triage — and 94% of the original findings turned out to be noise, not real risk.</li>
<li>The specific failure modes are alert fatigue (too much noise at default sensitivity), ownership dumped on developers with no support, and blocking with no actionable guidance — each has a targeted fix, not just "turn the scanner off" or "tolerate the friction."</li>
</ul>
</div>

---

## Part 4: Getting the Balance Right — Blocking vs. Advisory, and Security Champions

### What should actually block a merge, and what shouldn't

The fix brightpay's security team eventually landed on generalizes into a policy any team can apply: **block on a small, curated, high-confidence rule set** — rules with a measured false-positive rate under roughly 5% in *your own* codebase, not a vendor's global average — evaluated only against **net-new code** (the actual diff), not the whole file, because gating a PR on a pre-existing finding it didn't introduce punishes the wrong change and teaches people to dread touching old files. **Everything else runs as advisory**: the full, uncurated ruleset still runs and still posts findings as PR comments, so nothing is silenced — it just doesn't stop the merge. Dependency findings follow the same shape: block only on critical-severity CVEs that have a known fix available, since blocking on a CVE with no upgrade path does nothing but stall work indefinitely with no way to resolve it. Secret scanning is the deliberate exception to almost everything above — it blocks on *any* match, at *any* severity, regardless of whether the credential is in new code or was sitting in the repo's history for years, because a live credential is exploitable the instant it exists in a reachable repo, independent of whether this particular PR is the one that introduced it. Session 11.2 builds an entire session around exactly why that exception is correct and what to actually do once a secret is found.

<div class="code-window">
<div class="code-window-bar">
<span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
<span class="filename">blocking-vs-advisory-policy.txt</span>
</div>
<pre><code>BLOCK the merge:
  - any secret-scanning match, any severity, net-new OR baseline (no exception)
  - SAST findings: curated high-confidence rules only, high/critical severity,
    net-new lines only (the diff, not the whole file)
  - SCA findings: critical-severity CVEs WITH a known fix available

ADVISORY (PR comment, does not block):
  - everything else -- full ruleset findings outside the curated set,
    medium/low severity, findings on pre-existing code the PR didn't touch,
    CVEs with no fix available yet

After brightpay's redesign: median time-to-merge back to 43 minutes,
suppression comments down to 4/week, and the two genuinely serious
net-new findings the curated set caught in the following month (a SQL
injection via string formatting, an eval() of user-controlled input)
were both fixed before merge, same working day.</code></pre>
</div>

### Security champions: distributing ownership without dumping it

The other half of the brightpay fix was organizational, not technical: a small central security team cannot personally triage every finding across every team without becoming exactly the bottleneck the 190-item backlog describes. The **security champions model** designates one engineer per team — not a full-time security hire, typically 10–20% of their time — trained by the central security team on threat modeling and the team's own curated ruleset, who becomes the first line of triage for advisory findings and escalates only genuine, ambiguous, or high-impact cases upward. This is the mechanism that makes "distribute security ownership" concrete instead of aspirational: the central team stays small and focused on curating the blocking ruleset, handling real escalations, and reviewing the advisory backlog on a schedule (brightpay reviews theirs quarterly) — rather than being copied on every PR comment across every repository.

<details class="go-deeper">
<summary>Go Deeper: if the blocking set only has ~35 rules, doesn't that mean most vulnerabilities go uncaught?</summary>
<p>
No — it means most vulnerability *categories* still get scanned by the full ruleset, just not in blocking mode. The curated set isn't "the only rules that run," it's "the only rules allowed to stop a merge." A finding outside the curated set still shows up as a PR comment the same day the code is written — still shifted left, still visible immediately, still cheaper to fix than a post-release discovery. The curation decision is specifically about the cost of a false positive: a blocking false positive stops real, shipped work company-wide, so that gate has to be reserved for rules the team has actually measured as reliable in their own code, not rules that sound serious in a vendor's marketing copy. A rule with a 40% false-positive rate teaches people to ignore the tool if it blocks merges; the exact same rule, running in advisory mode, still catches the 60% of real findings without training anyone to route around it.
</p>
</details>

### How this connects to the rest of Week 11

This session's blocking-vs-advisory framework is the lens the next three sessions apply to specific, concrete risks: **Session 11.2** goes deep on secrets — why they're the correct exception to the net-new rule, and what actually needs to happen once one is found (rotation, not just deletion from git history). **Session 11.3** goes deep on supply chain — SCA, SBOMs, and verifying what's actually running in a build versus what's merely declared in a manifest. **Session 11.4** applies this exact shift-left logic to prompt injection — an AI-era risk that doesn't map cleanly onto SAST, SCA, or secret scanning at all, and requires CI gates built for a category of problem this session's three tools were never designed to catch. Every one of those sessions assumes you already know the difference between "shifted left" and "shifted left *well*" — this chapter is that difference, made concrete.

<div class="quick-recap">
<span class="label">Quick recap</span>
<ul>
<li>A workable policy blocks only on a small, curated, high-confidence rule set evaluated against net-new code, plus critical CVEs with an available fix — everything else runs advisory, visible but non-blocking.</li>
<li>Secret scanning is the deliberate exception: it blocks on any match, any severity, net-new or baseline, because a live credential is exploitable regardless of when it was committed — the subject of Session 11.2.</li>
<li>The security champions model distributes triage ownership to one trained engineer per team instead of routing every finding through a small central team that becomes the bottleneck — the organizational half of the fix, not just a policy change.</li>
</ul>
</div>

---

## Points to Remember

- **DevSecOps means continuous, automated security checks on every commit and PR, with distributed ownership** — not a product, and not the same thing as "we turned a scanner on."
- **SAST, SCA, and secret scanning each answer a structurally different question**: does my own code match a dangerous pattern, does a dependency have a known CVE, and is a live credential sitting in this repo right now — none substitutes for another.
- **Turning on a full default ruleset in blocking mode against an existing codebase is the default failure mode, not an edge case** — brightpay-checkout's numbers (340 findings, 6-hour merge times, 47 suppressions/week, 94% noise) show exactly what it costs.
- **The fix is a deliberate blocking-vs-advisory split**: block only on a curated, high-confidence rule set against net-new code, plus fixable critical CVEs — everything else stays visible but non-blocking.
- **Secret scanning is the correct exception to the net-new rule** — it blocks on any match, any severity, regardless of when the credential was committed, because it's exploitable the instant it exists.
- **The security champions model distributes triage** — one trained engineer per team as first-line owner, escalating only real issues, so the central security team curates policy instead of personally triaging every finding.
- **This session's framework is the lens Sessions 11.2–11.4 apply to secrets, supply chain, and prompt injection specifically** — each is shift-left security applied to one concrete, high-stakes category of risk.

---

## Quick Check: Fill in the Blanks

1. "Shift left" refers to moving security checks __________ in the lifecycle, where a fix costs minutes instead of a hotfix and incident review.
2. SAST scans your own source code; SCA scans your __________; secret scanning looks for live credentials committed to git.
3. A __________ check fails CI and prevents merge until resolved; an advisory check only posts a comment and doesn't stop the merge.
4. In the brightpay-checkout story, inline suppression comments rose from about 2 per week to __________ per week within a month.
5. A workable blocking policy evaluates SAST findings only against __________ code — the actual diff, not the whole file.
6. Secret scanning is the deliberate exception to the net-new rule because a live credential is exploitable __________ of when it was committed.
7. The __________ model designates one trained engineer per team as the first line of triage, instead of routing every finding through a small central security team.

**Answers:** 1. earlier — 2. dependencies — 3. blocking — 4. 47 — 5. net-new — 6. regardless — 7. security champions

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-11/session-11.1-quiz.md`](../../assessments/quizzes/week-11/session-11.1-quiz.md) · Answer key: [`assessments/answer-keys/week-11/session-11.1-quiz-answers.md`](../../assessments/answer-keys/week-11/session-11.1-quiz-answers.md)

Interview-style questions for this topic:

1. *"What's the difference between 'we added a scanner to CI' and actually practicing DevSecOps?"*
2. *"Explain the structurally different question each of SAST, SCA, and secret scanning answers."*
3. *"Walk through why turning on a full default ruleset in blocking mode against an existing codebase predictably backfires — name the specific failure modes, not just 'it caused friction.'"*
4. *"Design a blocking-vs-advisory policy for a new scanner rollout, and justify why secret scanning should be treated differently from SAST and SCA."*
5. *"What problem does the security champions model solve that a small central security team, by itself, structurally cannot?"*

---

## Core path — guided activity

**Build a CI gate classifier.** You'll write a small Python script that takes `findings.json` — a mixed batch of SAST, SCA, and secret-scanning findings from one pull request — and `policy.json` — a curated blocking policy — and classifies each finding as `block` or `advisory`, then decides whether the PR as a whole should be blocked. Full instructions: [`codebase/exercises/week-11/session-11.1/`](../../codebase/exercises/week-11/session-11.1/).

## Pro path — extended challenge

You'll design a **phased shift-left rollout plan** for a payments company about to turn SAST, SCA, and secret scanning on across 14 microservices at once — deciding which services pilot first, what the blocking policy should be per tool, and how to staff a security champions program without repeating brightpay-checkout's mistake. Full instructions: [`chapters/session-11-1-devsecops-fundamentals/project/index.html`](../../chapters/session-11-1-devsecops-fundamentals/project/index.html).

## What's next

Session 11.2 — **Secrets** — takes this session's one deliberate exception (secret scanning always blocks) and makes it concrete: how secrets actually leak, why deleting a leaked secret from git history isn't enough, and what a real rotation workflow looks like end to end.
