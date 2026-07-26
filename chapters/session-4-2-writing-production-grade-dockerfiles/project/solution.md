# Solution & Reasoning: `inventory-sync`

## The filled-in Dockerfile

```dockerfile
# ---- build stage ----
FROM python:3.12-slim AS builder
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential \
       libpq-dev \
       python3-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --user -r requirements.txt
COPY . .

# ---- runtime stage ----
FROM python:3.12-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       libpq5 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=builder /root/.local /root/.local
COPY --from=builder /app .
ENV PATH=/root/.local/bin:$PATH
CMD ["python", "main.py"]
```

## Stage-by-stage reasoning

**TODO 1 — builder stage.** Base: `python:3.12-slim` (glibc-based Debian, justification below). System packages: `build-essential` (provides `gcc`/`g++`/`make` — the actual compiler toolchain `psycopg2`'s `setup.py` invokes), `libpq-dev` (PostgreSQL's client library **development** package — headers and the linkable artifact `psycopg2` compiles and links against), and `python3-dev` (CPython's own header files, needed to build any Python C extension at all). `pip install --user` keeps the installed packages in a predictable, easy-to-copy location (`/root/.local`) rather than scattered across system site-packages.

**TODO 2 — runtime stage.** Base: `python:3.12-slim` again — same family, but a *fresh* stage that never installed `build-essential`/`libpq-dev`/`python3-dev` at all. System package: `libpq5` only — the runtime shared library `psycopg2`'s already-compiled `.so` dynamically links against at process start. This is deliberately **not** `libpq-dev`: the runtime stage never compiles anything, so it has no use for headers or static build artifacts, only the shared object the compiled extension needs to resolve at runtime. Installing `libpq-dev` here "to be safe" would silently drag the entire build toolchain's dependency chain back into the image you were trying to shrink.

**TODO 3 — cross-stage copy.** `COPY --from=builder /root/.local /root/.local` brings across the installed Python packages (including the compiled `psycopg2` extension) without bringing `build-essential`, `libpq-dev`, or `python3-dev` along — those never exist in the runtime stage's filesystem at all, because it's a separate `FROM` that simply never installed them. `COPY --from=builder /app .` brings the application source. Nothing from the compiler toolchain crosses the stage boundary; only `COPY --from=` statements move data between stages, and this Dockerfile only asks for two specific, narrow things.

## The base-image justification (glibc vs. Alpine)

`python:3.12-slim` (Debian, glibc) was chosen over `python:3.12-alpine` (musl) for one specific, technical reason: PyPI's precompiled wheels for `psycopg2`-adjacent tooling and most PostgreSQL client library guidance assume glibc, and building `psycopg2` from source against musl introduces a real, documented category of subtle runtime behavior differences that most teams have never load-tested against. Since this dependency is already being compiled from source specifically to avoid the binary wheel's bundled, potentially-out-of-sync `libpq`/OpenSSL, adding a *second* unusual, less-traveled build configuration (musl) on top of that first deliberate choice compounds risk for a size saving that matters less here than it did for the Core exercise's pure-JS app. `-slim` gives most of Alpine's size benefit (compared to the full `python:3.12` image) while staying on the well-trodden, glibc-compatible path this specific dependency actually needs.

## What an architect is actually being graded on here

Getting a working Dockerfile for this scenario is Core-level competence once multi-stage builds are understood at all. The Pro-path judgment call is knowing to ask, and answer, three separate questions before writing a single `FROM` line: *what does compiling this dependency need that running it never will* (build-essential, libpq-dev, python3-dev vs. libpq5), *which base image is actually appropriate for a native-compiled dependency, and why* (glibc vs. musl, argued from the dependency's own build assumptions, not a blanket size preference), and *what exactly needs to cross the stage boundary, and what must never be allowed to* (the compiled packages and source, never the compiler or the dev headers). Those three questions, asked explicitly and in writing, are what separate an architect's Dockerfile from one that merely happens to build.
