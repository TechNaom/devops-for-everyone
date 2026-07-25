# Session 2.4 Project: Configurable Disk-Usage Checker

The Pro-path build for Session 2.4 — take the chapter's own `diskcheck.py`
worked example and extend it with the two things that separate a script one
person runs from a tool a team can actually adopt:

1. **A JSON config file** for paths and threshold, so a team can check a
   config file into version control per host or per environment, instead
   of every engineer remembering (or mis-remembering) the right CLI flags
   by hand every time.
2. **Real `logging`-module output with a `-v`/`-vv` verbosity flag**,
   instead of ad hoc `print()` diagnostics, so an on-call engineer can dial
   up diagnostic detail for one specific run without editing or
   redeploying the script.

## What you'll build

Fill in the three `# TODO` functions in `starter.py`:

- **`configure_logging(verbosity)`** — map a `-v` count (0, 1, 2+) to a
  logging level (`WARNING`, `INFO`, `DEBUG`) via `logging.basicConfig`,
  writing to stderr.
- **`load_config(path)`** — load a JSON config file, handling
  `FileNotFoundError`, `PermissionError`, and `json.JSONDecodeError`
  specifically, each with a clear `log.error(...)` message instead of a
  raw traceback.
- **`resolve_settings(args, config)`** — merge CLI arguments and a config
  dict into final `(paths, threshold)` settings, with CLI values always
  winning when both are supplied.

`build_parser()`, `check_path()`, and `main()` are already complete and
wire everything together — your job is the config/logging layer, not the
CLI or the disk-usage check itself (that part is this chapter's own
worked example, unchanged).

## Example run, once complete

A sample config is provided at `config.json`:

```json
{
  "paths": ["/", "/var", "/home"],
  "threshold": 85
}
```

```bash
# Config supplies everything
python solution.py --config config.json

# CLI threshold overrides the config's threshold; paths still come from config
python solution.py --config config.json --threshold 95

# CLI paths override the config's paths entirely
python solution.py /tmp --config config.json

# Dial up diagnostics without touching the script
python solution.py --config config.json -v
python solution.py --config config.json -vv
```

`-v` prints an `INFO` line per path as it's checked; `-vv` additionally
prints `DEBUG` lines showing the resolved settings and every path check as
it starts — both on stderr, so they never contaminate the CRITICAL/OK
result lines on stdout.

## Ideas to make it your own (optional stretch goals)

- Add a `per_path_thresholds` key to the config format (e.g.
  `{"paths": {"/": 90, "/var": 70}}`) so a noisy log volume and a stable
  root partition can have different tolerances instead of one blanket
  threshold for every path — reason about what `resolve_settings` needs to
  change to support both the old flat-list format and this richer one.
- Add a `--dry-run` flag that loads and prints the fully resolved settings
  (paths, threshold, where each came from) without actually calling
  `shutil.disk_usage` — genuinely useful for verifying a config file is
  being parsed the way you expect before trusting it in a cron job.
- Consider what should happen if `--config` is given but a path inside it
  no longer exists on this host (a config written for one server, copied to
  another). Does silently skipping it hide a real problem, or is failing
  loudly the safer default for an ops tool? There's a real trade-off here,
  not a single right answer — be ready to defend whichever you pick.

## Why this project matters

This is the actual gap between a script and a tool. The Core-path exercise
proves you can write a correct, well-structured CLI from scratch. This
project asks a harder, more architect-shaped question: what does this same
tool need so a team of five engineers, running it against a dozen
different hosts with different tolerances, can actually adopt it without
everyone hand-editing the script itself? Externalized configuration and
real, level-based logging are two of the most common answers to that
question in production tooling — and they're the same two answers that
show up again and again once you start writing operational tooling that
outlives the person who wrote it.
