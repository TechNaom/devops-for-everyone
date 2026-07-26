# Solution: Rewrite a Bloated Dockerfile

## What changed, and why

**Base image: `node:20` (full Debian) → `node:20-alpine` in both stages.**
This app has exactly one runtime dependency (`express`), which is pure JavaScript with no native/compiled addons — so there's no glibc-vs-musl compatibility risk (Part 1's gotcha), and Alpine's size advantage is safe to take here with no caveats. If this service depended on a package with a precompiled native binding, `node:20-slim` (glibc, still Debian-based, still meaningfully smaller than the full image) would be the more honest choice.

**Single stage → two stages (`builder` + runtime).**
The `builder` stage installs everything (`npm install`, pulling in `devDependencies` like `typescript` and `@types/*`) and runs `npm run build`. That entire stage — the TypeScript compiler, the dev-only type packages, the raw `.ts` source — is discarded once the build finishes. The runtime stage starts over from a clean `node:20-alpine`, installs only production dependencies (`--omit=dev`), and pulls across just the compiled output via `COPY --from=builder /app/dist ./dist`. The final image never contains a compiler or a single `devDependency`.

**Instruction order: manifests before source, in both stages.**
`package.json`/`package-lock.json` are copied and installed *before* `COPY app/ .` in the builder stage, so a pure source change (editing `src/index.ts` with no dependency change) only busts the final `COPY`/`RUN npm run build` layers — the `npm install` layer stays cached. The naive Dockerfile copied everything first, so every rebuild reinstalled all dependencies from scratch regardless of what actually changed.

**`npm install` → still `npm install`, but note on `npm ci`.**
This solution keeps `npm install` for portability (it works even without a committed lockfile in this teaching repo); in a real production Dockerfile with a committed `package-lock.json`, prefer `npm ci` in both stages — it installs exactly what the lockfile specifies and fails loudly on a lockfile/manifest mismatch, instead of silently resolving new versions.

**`.dockerignore` added.**
Excludes `node_modules` (must be installed fresh inside the container, never copied from the host — a host `node_modules` can contain platform-specific native binaries built for the wrong OS/architecture), `dist` (rebuilt inside the container), and repo metadata that has no business in a build context at all.

**`USER node` added.**
Not this session's core topic, but free to add and directly sets up Session 4.3 (Container Security) — the official Node images ship a pre-created, unprivileged `node` user for exactly this purpose.

## The actual size/security difference

| | Naive (`node:20`, single-stage) | Multi-stage (`node:20-alpine`) |
|---|---|---|
| Base image alone | ~1.1GB (full Debian userland) | ~50–60MB (Alpine) |
| TypeScript compiler in final image | Yes (globally installed, plus in `devDependencies`) | No — discarded with the builder stage |
| `devDependencies` in final image | Yes | No |
| Raw `.ts` source in final image | Yes | No |
| Runs as root | Yes (no `USER` set) | No (`USER node`) |
| Approximate final image size | **1.1GB+** | **~150–200MB** |

The exact numbers will vary by architecture and the versions resolved at build time — build both and run `docker images` yourself to see your real numbers — but the *shape* of the difference (multi-stage landing at roughly a fifth to an eighth of the naive image, with an entire category of build tooling removed) is the real, structural result of applying these three disciplines together, not a one-off measurement.
