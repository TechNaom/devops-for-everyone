# Session 3.5: Pipeline-as-Code

**Week:** 3 — Continuous Integration
**Format:** Live session + self-paced exercise + quiz
**Reading time:** ~25–30 minutes

---

## Why this chapter exists

By Session 3.2 you designed a build pipeline as a concept — stages, caching, artifacts. By 3.3 you wired real test automation into it. This chapter is about the layer underneath all of that: the actual file that defines the pipeline, where it lives, and how the engine that runs it — GitHub Actions, in this chapter's concrete examples, though the ideas transfer directly to GitLab CI, CircleCI, and the rest — actually executes it. And it's about the single idea that lets a CI pipeline scale from "one repo's build script" to "the same reviewed, versioned pipeline shape shared correctly across dozens of repos": the reusable workflow.

This is the same "everything as code" argument you'll see again in Week 7 applied to infrastructure — except it shows up here first, because most teams write their first pipeline definition long before they write their first Terraform file.

---

## Part 1: Why the Pipeline Belongs in Code, Not a Web UI

### The web-UI pipeline you don't actually own

Plenty of CI systems predate the idea of a pipeline-as-a-file. Classic Jenkins, configured entirely through its web UI, is the canonical example: a build job is a collection of settings — a source URL, a list of build steps, a set of triggers — stored in Jenkins' own internal database, editable only by clicking through screens inside Jenkins itself. Nothing about that job exists anywhere near the code it builds. It isn't in the repository. It isn't reviewed in a pull request. It has no history you can `git blame`. If the person who configured it leaves, or forgets which of the fourteen checkboxes they ticked eighteen months ago, the pipeline's actual behavior becomes something the team has to reverse-engineer by clicking around, not something they can just read.

### The pipeline-as-code alternative

A **pipeline-as-code** approach flips this entirely: the pipeline definition is a YAML file, committed to the same repository as the application code it builds, versioned with the same Git history, and reviewed through the same pull-request process as everything else. In GitHub Actions terms, that's a file like `.github/workflows/ci.yml`; in GitLab CI, `.gitlab-ci.yml` at the repo root. Either way, the pipeline is source code now, not configuration state living in some other system's database.

This isn't a stylistic preference — it buys four concrete things a UI-configured pipeline structurally cannot:

- **Reviewable via pull request.** A change to how the pipeline builds, tests, or deploys goes through the exact same review process as a change to application logic. A teammate can look at a diff and ask "why did we drop the integration-test stage?" the same way they'd ask about any other code change. A UI-based Jenkins job change is invisible to review entirely — someone just clicks "Save," and the next person to notice is whoever gets paged when a deploy behaves differently.
- **Versioned alongside the code it builds.** If you check out commit `a3f9c2d` from six months ago, `.github/workflows/ci.yml` at that commit is *exactly* the pipeline that built and tested that commit — not today's pipeline configuration applied retroactively to old code. This matters enormously when you're debugging why an old release behaved a certain way, or reproducing a build from a tagged version.
- **Reproducible.** Anyone with repo access can read the exact sequence of steps that runs on every push, without needing separate access to a CI system's admin panel. Onboarding a new engineer means pointing them at a file, not walking them through a UI tour.
- **Diffable.** `git diff` on a workflow file shows precisely what changed, when, and (via `git blame` and commit messages) why. Two workflow files can be compared line by line. A UI configuration has no native diff at all — you're stuck comparing screenshots, if anyone thought to take them.

Notice the shape of this argument, because it will recur, nearly word for word, in Week 7 when the same case gets made for infrastructure: instead of clicking through a cloud console to create a server, you write a Terraform file that describes the server, commit it, and let the same review-and-version discipline apply. Pipeline-as-code is "everything as code" arriving first, for the thing most teams touch daily before they ever touch infrastructure directly.

<details class="go-deeper">
<summary>Go Deeper: does pipeline-as-code eliminate all UI configuration?</summary>

No — and it's worth being precise about the boundary. Things like *which* branches are protected, *who* is allowed to approve a deploy, and repository secrets themselves are typically still configured through a web UI (or, at more mature organizations, through Terraform providers that manage the platform itself — a further turn of the same screw). What moves into code is the pipeline's *logic*: which stages run, in what order, with what commands, under what conditions. The trigger conditions, the environment names, and secret *values* often stay in platform settings for good reason — you don't want a plaintext API key sitting in a Git history forever, reviewable by anyone who can read the repo.
</details>

---

## Part 2: Actions Internals — Workflows, Jobs, Steps, Runners

To reason correctly about anything more advanced — and to debug a broken pipeline instead of guessing — you need the actual execution model, not just the YAML shape.

**A workflow** is the whole file — `.github/workflows/ci.yml` — the top-level unit GitHub Actions understands. A single repository can have many workflow files, each triggered independently (one for CI on every push, a separate one for a nightly security scan, another for a manual release process).

**A job** is a unit of work inside a workflow, declared under the `jobs:` key. Each job gets a *fresh, ephemeral runner* — this is the detail most learners gloss over and then get confused by later. A **runner** is a virtual machine (GitHub-hosted) or a machine/container you provide yourself (self-hosted) that gets provisioned specifically to execute one job, runs that job's steps in sequence, and is then thrown away. Nothing in a runner's filesystem persists between jobs, and by default nothing persists between separate *runs* of the same workflow either — which is precisely why caching (Session 3.2) and artifact upload/download exist: without them, a `test` job that runs after a `build` job wouldn't be able to see anything the `build` job produced, because it's executing on a completely different, disposable machine.

**A step** is one command or one action invocation inside a job, run sequentially on that job's single runner, sharing its filesystem for the job's lifetime.

**Triggers**, declared under `on:`, define what causes the workflow to run at all:

```yaml
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  schedule:
    - cron: "0 3 * * *"
  workflow_dispatch:
```

`push` and `pull_request` fire on the obvious Git events (scoped here to `main`, so pushes to feature branches don't trigger it directly — the pull request event covers that case). `schedule` runs on a cron expression regardless of any code change, useful for nightly jobs like dependency-vulnerability scans. `workflow_dispatch` adds a manual "Run workflow" button in the GitHub UI (and a matching API call), letting a human kick the pipeline off on demand — commonly used for deploys that shouldn't happen automatically on every merge.

The execution model detail that trips people up most often: **jobs run in parallel by default.** If a workflow declares `lint`, `test`, and `build` as three separate jobs with no relationship declared between them, GitHub Actions starts all three at once, on three separate runners, the moment the workflow triggers. If `build` actually depends on `test` having passed first — you don't want to spend runner-minutes building code that failed its tests — you declare that explicitly with `needs:`:

```yaml
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - run: echo "linting"

  test:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - run: echo "testing"

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - run: echo "building"
```

`needs: lint` doesn't just document a dependency — it changes real scheduling behavior: `test` will not start until `lint` completes successfully, and if `lint` fails, `test` and `build` are skipped entirely by default. `needs` also accepts a list (`needs: [lint, test]`) when a job genuinely depends on more than one predecessor. Get this wrong — omit `needs` where a real dependency exists — and you'll see a `test` job start executing against code that hasn't been confirmed to lint cleanly yet, silently wasting runner time and occasionally producing confusing, order-dependent failures.

---

## Part 3: Reusable Workflows — One Pipeline, Many Repos

### The organization-scale problem

A five-repo startup can get away with copy-pasting a similar-looking `ci.yml` into each repo. A hundred-repo organization cannot. Once "lint → test → build → deploy" needs to look roughly the same across dozens of services, copy-paste stops being a shortcut and starts being a liability: each repo's copy drifts slightly the moment someone tweaks it locally to fix a one-off problem, and there is no single place to fix a genuine bug in "how we all deploy" — you'd have to find and patch every copy, and you will miss some.

### The actual mechanism

A **reusable workflow** is a normal workflow file that, instead of (or in addition to) `push`/`pull_request` triggers, declares `on: workflow_call:` — which makes it *callable* from other workflows, the same way a function is callable from other code. It declares typed `inputs` and `secrets` it expects to receive, the same way a function declares parameters:

```yaml
# .github/workflows/reusable-ci.yml
name: Reusable CI Pipeline

on:
  workflow_call:
    inputs:
      environment:
        description: "Deployment environment (staging or production)"
        required: true
        type: string
      node-version:
        description: "Node.js version to use for build and test"
        required: false
        type: string
        default: "20"
    secrets:
      deploy-token:
        description: "Token used to authenticate against the deployment target"
        required: true

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ inputs.node-version }}
      - run: npm ci
      - run: npm run lint

  test:
    needs: lint
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ inputs.node-version }}
      - run: npm ci
      - run: npm test

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ inputs.node-version }}
      - run: npm ci
      - run: npm run build

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment: ${{ inputs.environment }}
    steps:
      - name: Deploy
        env:
          DEPLOY_TOKEN: ${{ secrets.deploy-token }}
        run: ./deploy.sh --env ${{ inputs.environment }} --token "$DEPLOY_TOKEN"
```

A *calling* workflow, living in an application repo, then invokes this whole thing at the job level with `uses:` instead of `runs-on:`/`steps:`:

```yaml
# .github/workflows/ci.yml (in the application repo)
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  pipeline:
    uses: my-org/shared-workflows/.github/workflows/reusable-ci.yml@v1
    with:
      environment: production
      node-version: "20"
    secrets:
      deploy-token: ${{ secrets.DEPLOY_TOKEN }}
```

A few semantics worth being precise about, because they're easy to get subtly wrong:

- The reference `my-org/shared-workflows/.github/workflows/reusable-ci.yml@v1` names an *owner/repo*, a *path* to the workflow file, and a *ref* (a tag, branch, or commit SHA) — pinning to `@v1` (a tag) rather than `@main` means the shared workflow only changes for calling repos when the shared repo's maintainers cut a new tag, not the instant someone merges to its `main`.
- A job that calls a reusable workflow with `uses:` cannot *also* declare `runs-on:` or `steps:` in that same job — it's one or the other. The calling job becomes, in effect, a pointer to an entire other set of jobs.
- Secrets are **not** inherited automatically. Each one the reusable workflow declares as `required: true` must be explicitly passed under `secrets:` in the caller — unless the caller uses the shorthand `secrets: inherit`, which forwards every secret available to the calling workflow. Passing secrets explicitly, one by one, is usually the more deliberate and auditable choice for a shared workflow used by many repos with different secret sets.
- Update the shared logic once, in `shared-workflows`, cut a new tag, and every calling repo picks it up on its own schedule (by bumping which tag it references) — instead of someone hand-patching forty copy-pasted YAML files and hoping they got them all.

---

## Part 4: Composite Actions vs. Reusable Workflows

These two mechanisms solve adjacent but distinct problems, and picking the wrong one is a common early mistake.

A **composite action** bundles a *sequence of steps* into a single reusable step. It lives in its own repo (or a subdirectory) with an `action.yml` file declaring `runs: using: composite`, and gets invoked with a single `- uses: my-org/my-action@v1` line *inside* an existing job — it runs on that job's runner, alongside that job's other steps, sharing its filesystem and environment.

A **reusable workflow** bundles *entire jobs* — potentially several of them, with their own dependency graph via `needs:`, each getting its own fresh runner. It's invoked with `uses:` at the *job* level, not the step level, and effectively replaces what would otherwise be that job's own `runs-on:`/`steps:` definition.

The rule of thumb: if what you want to standardize is "these five commands always run in this order" (checking out code, setting up a language runtime, installing dependencies, running a linter) — that's almost always a *composite action*, because it's meant to be dropped into other people's jobs as one step among several. If what you want to standardize is "our whole CI shape — lint, then test, then build, then a gated deploy" — that's a *reusable workflow*, because it spans multiple jobs with real ordering and parallelism relationships between them, not just a linear sequence of commands inside one job.

<div class="quick-recap">

- **Composite action:** bundles steps into one reusable step; invoked with `uses:` inside a job's `steps:` list; runs on that job's runner.
- **Reusable workflow:** bundles whole jobs; invoked with `uses:` at the job level via `workflow_call`; each job gets its own fresh runner.
- Use a composite action for a repeated sequence of commands; use a reusable workflow for a repeated pipeline *shape*.

</div>

---

## Points to Remember

- **Pipeline-as-code** means the CI/CD definition is a versioned file committed alongside the application code, giving you PR review, Git history, reproducibility, and real diffs — none of which a web-UI-configured pipeline can offer.
- **Workflows contain jobs; jobs contain steps; each job runs on its own ephemeral runner** — a disposable VM or container provisioned for that job alone, which is why artifacts and caching exist: nothing persists across jobs or runs by default.
- **`on:` defines triggers** — `push`, `pull_request`, `schedule` (cron), and `workflow_dispatch` (manual) are the ones you'll use constantly.
- **Jobs run in parallel unless you declare `needs:`** — an easy, expensive mistake is forgetting a real dependency and letting a slower or costlier job start before a cheaper gatekeeping job (like lint) has confirmed it's worth running at all.
- **Reusable workflows** (`on: workflow_call`, with typed `inputs` and `secrets`) let an organization define "the shape of CI" once and have every repo call it, instead of copy-pasting YAML that inevitably drifts. Secrets must be passed explicitly (or via `secrets: inherit`) — they are never automatically shared.
- **Composite actions bundle steps into a step; reusable workflows bundle jobs into a job reference** — picking the right one depends on whether you're standardizing a command sequence or an entire multi-job pipeline shape.

---

## Quick Check: Fill in the Blanks

1. A pipeline definition committed to the repository, reviewed via pull request, is called __________-as-code.
2. Each job in a GitHub Actions workflow executes on its own fresh, ephemeral __________.
3. By default, jobs in a workflow run in __________ unless a dependency is declared with `needs:`.
4. A reusable workflow is triggered by declaring `on: __________:` instead of (or alongside) `push`/`pull_request`.
5. A __________ action bundles a sequence of steps into a single reusable step, while a reusable workflow bundles entire jobs.

**Answers:** 1. pipeline — 2. runner — 3. parallel — 4. workflow_call — 5. composite

---

## Quiz and Interview Questions

Full quiz: [`assessments/quizzes/week-03/session-3.5-quiz.md`](../../assessments/quizzes/week-03/session-3.5-quiz.md) · Answer key: [`assessments/answer-keys/week-03/session-3.5-quiz-answers.md`](../../assessments/answer-keys/week-03/session-3.5-quiz-answers.md)

Interview-style questions for this topic:

1. *"Why would a team move a CI/CD pipeline out of a web UI and into a YAML file in the repo? What does that actually buy them, concretely?"*
2. *"Explain what a GitHub Actions runner actually is, and why artifacts and caching exist because of how runners work."*
3. *"Walk me through how you'd design a reusable workflow that a dozen repos could call, each needing a slightly different deployment target."*
4. *"What's the difference between a composite action and a reusable workflow, and how do you decide which one to build for a given problem?"*
5. *"A job you expect to run after another job is starting immediately, in parallel, instead of waiting. What's the most likely cause, and how do you fix it?"*

## Core path — guided activity

**Fix the Reusable Workflow Wiring.** You'll be given a reusable workflow with a `workflow_call` trigger that's missing a required input declaration, and a calling workflow that tries to invoke it — but the wiring is broken, so the pipeline either fails outright or silently doesn't behave the way the calling repo needs. Your job is to find and fix both sides so the reusable workflow is invoked correctly with the right inputs. Full instructions: [`codebase/exercises/week-03/session-3.5/`](../../codebase/exercises/week-03/session-3.5/).

## Pro path — extended challenge

Design a single reusable workflow shared across three hypothetical repos with slightly different needs — for example, one of the three requires an extra deployment-approval step the other two don't. Use `workflow_call` inputs to parameterize that difference (which environment a job targets, whether an approval-gated environment is used) rather than forking the workflow into three near-identical copies. The point of the exercise is recognizing when a difference between callers is a parameter, not a reason to fork.

## What's next

Session 3.6 — **Week 3 Lab: Mini Build Day** — puts CI pipeline design, testing automation, and pipeline-as-code together in one build: a CI pipeline that tests a Python service *and* validates a model artifact before merge.
