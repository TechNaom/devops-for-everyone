# Exercise: Module Interface Contract Checker

**Session:** 7.3 — Modules & Reusable Infrastructure
**Format:** Self-paced, Python (stdlib only) — no Terraform binary needed.

## The idea

Session 7.3 argues that a Terraform module is a function: it declares an
interface (input variables — some required, some optional with a sane
default) and callers instantiate it via a `module` block, supplying
whatever inputs that call site needs. Before `terraform apply` ever
provisions anything, `terraform plan` (and Terraform's own variable
validation) checks every call site against that declared interface —
does this call site supply every required variable, and does it only
pass variables the module actually knows about?

This exercise has you build exactly that check, offline, in plain
Python: given a module's declared variable schema and a list of call
sites (each one the JSON equivalent of a `module "..." { ... }` block),
flag every call site that:

1. is **missing a required variable** (declared `required: true`, not
   supplied, and with no default to fall back on),
2. **passes a variable the module doesn't declare at all** (a typo, or a
   stale variable removed from a newer module version), or
3. **passes a variable with the wrong type** (e.g. a string `"4"` where
   the module declares `gpu_count` as `number`).

**Note:** there is no real Terraform binary involved anywhere in this
exercise — no `terraform init`, `plan`, or `apply`. This is a pure,
offline logic simulation of the interface-contract-checking idea, built
so you can run and validate it entirely without a cloud account or an
installed Terraform toolchain.

## Files

- `module_schema.json` — the declared variable interface for this
  chapter's `gpu-node-pool` module: `team_name`, `gpu_type`, and
  `gpu_count` are required; `priority_class` (default `"standard"`) and
  `enable_autoscaling` (default `true`) are optional. This is the JSON
  equivalent of the module's `variables.tf`.
- `call_sites.json` — five call sites modeled on real teams calling the
  module: two are fully valid, and three each carry a different, realistic
  mistake (a missing required variable plus a typo'd variable name, a
  wrong-typed value plus an unknown variable, and an unknown variable
  alone).
- `contract_checker.py` — the script you'll complete. Four `TODO`
  functions (`load_schema`, `load_call_sites`, `check_call_site`,
  `run_checks`) are left for you to fill in; the `TYPE_MAP`, CLI entry
  point, and usage message are done for you.

## Run it

```bash
python -m py_compile contract_checker.py
python contract_checker.py module_schema.json call_sites.json
```

The first command produces no output if the file is syntactically valid.
The second should print one report block per call site (5 total) plus a
summary line, with no stack traces.

## Sample output (reference solution, against the files in this folder)

```
--- research_pool: VALID ---
  (all required variables present, no unknown vars, no type mismatches)
--- finetuning_pool: VALID ---
  (all required variables present, no unknown vars, no type mismatches)
--- batch_inference_pool: INVALID ---
  missing_required: ['gpu_count']
  unknown_vars:     ['gpu_cnt']
--- legacy_pool: INVALID ---
  unknown_vars:     ['node_taint']
  type_mismatches:  ['gpu_count (expected number, got str)']
--- codegen_pool: INVALID ---
  unknown_vars:     ['spot_instances']

2/5 call sites valid
```

Trace through *why* each invalid call site fails before you run your own
code:

- `batch_inference_pool` typo'd `gpu_count` as `gpu_cnt` — which means,
  mechanically, TWO things are wrong at once: the module's real,
  required `gpu_count` was never supplied at all (missing_required), AND
  the typo'd `gpu_cnt` key is something the module has never heard of
  (unknown_vars). A single typo produces two separate findings, not one.
- `legacy_pool` passes `gpu_count = "4"` (a JSON string) where the module
  declares `gpu_count` as `number` — this is exactly the kind of mistake
  that, in real Terraform, `terraform plan` catches immediately rather
  than letting it become a confusing provider-level type error later.
  It also passes an unrelated `node_taint` variable the module doesn't
  declare.
- `codegen_pool` is otherwise perfectly valid, but passes `spot_instances`
  — a reasonable-sounding variable that this particular module version
  simply doesn't expose.

## Watch out for: the bool/int trap

In Python, `bool` is a subclass of `int` — `isinstance(True, int)` is
`True`. If you type-check a `"number"` variable with a naive
`isinstance(value, (int, float))`, a call site that (accidentally) passes
`gpu_count = true` would pass the check, which is wrong. The reference
solution guards against this explicitly (see `_type_matches` in
`codebase/solutions/week-07/session-7.3/contract_checker.py`) — make sure
your own implementation does too.

## Checking your work

Compare your implementation and its output against
[`codebase/solutions/week-07/session-7.3/contract_checker.py`](../../../solutions/week-07/session-7.3/contract_checker.py)
— run it against the same `module_schema.json` and `call_sites.json` and
confirm your output matches line for line.
