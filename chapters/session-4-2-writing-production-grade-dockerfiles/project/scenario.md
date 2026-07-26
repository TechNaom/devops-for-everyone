# Scenario: `inventory-sync`

`inventory-sync` is a small Python worker that polls a partner system and writes rows into a PostgreSQL database. It has one dependency that makes this project genuinely harder than the Core exercise: it uses `psycopg2` (the source-distributed package, deliberately **not** `psycopg2-binary` — the maintainers themselves recommend against the binary build in production, since it bundles its own copy of `libpq` and OpenSSL that can silently drift out of sync with the system's).

## Why this is a real "which stage does this belong in" problem

Building `psycopg2` from source requires, at build time:

- A C compiler toolchain (`gcc`, `make`, and the standard build headers).
- `libpq-dev` — PostgreSQL's client library, **development** package: the headers and static/linkable artifacts needed to compile against it.
- `python3-dev` — Python's own header files, needed to build any C extension against the interpreter.

Once `psycopg2` is compiled into a Python package, actually **running** `inventory-sync` requires only:

- The Python interpreter itself.
- `libpq5` — the PostgreSQL client library's **runtime-only** shared object (no headers, no compiler needed) — `psycopg2`'s compiled `.so` dynamically links against this at runtime.
- The installed Python packages (`psycopg2`, plus whatever else is in `requirements.txt`).

Notice these are two different `libpq` packages entirely: `libpq-dev` (build-time, includes headers) and `libpq5` (runtime-only, just the shared library). Confusing these — installing `libpq-dev` in the final image "just to be safe," or forgetting `libpq5` (or its dev variant) entirely in the runtime stage and getting a linker error at import time — is the single most common real mistake with this exact dependency.

## The base-image question, for real this time

Unlike the Core exercise's pure-JavaScript app, `inventory-sync`'s core dependency is a compiled C extension linked against a system library. Alpine's musl libc is a real, live compatibility risk here — `psycopg2` built against musl behaves differently in some edge cases than the far more common glibc build most PostgreSQL deployment guides assume, and pre-built wheels for `psycopg2` on PyPI are built for glibc, not musl, so an Alpine-based build usually forces you into compiling from source anyway (which you were already doing, but it removes any option to fall back to a prebuilt wheel later). Debian-based `python:3.12-slim` is the more defensible, honest choice for this specific dependency.

## Your task

1. Read this file in full (done).
2. Open `dockerfile-template` and fill in the three `TODO` sections:
   - **TODO 1** — the builder stage's base image and the build-time system packages it needs to compile `psycopg2` from source.
   - **TODO 2** — the runtime stage's base image and the *runtime-only* system package(s) it needs, with an explicit one-line justification for why it's different from TODO 1's list.
   - **TODO 3** — the `COPY --from=builder` line(s) that bring only the compiled Python packages (not the compiler, not `libpq-dev`) into the runtime stage.
3. Write a short justification (a few sentences, in a comment block at the top of your filled-in file or a separate note) for your glibc-vs-Alpine base-image decision, using the reasoning above.
4. Compare against [`solution.md`](solution.md) once you've made a genuine attempt — it includes the full reasoning stage by stage, not just the finished Dockerfile.
