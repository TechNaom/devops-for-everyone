# Solution: `gpu-node-pool` Module Interface Design

Reference solution for the Session 7.3 Pro-path project.

## Files

- `gpu_node_pool_interface.json` -- the full designed variable interface:
  five variables (`team_name`, `gpu_type`, `gpu_count`, `priority_class`,
  `enable_autoscaling`) with types, required/optional status, sane
  defaults, and validation rules, plus a `hardcoded_conventions` block
  documenting the four things deliberately left out of the variable
  interface (tag schema, naming pattern, quota-request workflow, GPU node
  taint).
- `call_sites.json` -- three example call sites for different teams
  (`research`, `finetuning`, `batch-inference`), each exercising a
  different combination of required values, an overridden default, and
  (for `batch-inference`) both defaults overridden.
- `JUSTIFICATION.md` -- the full written justification: why each of the
  five variables genuinely needs to vary per caller, why each of the four
  hardcoded conventions should NOT be a variable, and an honest accounting
  of this design's leaky-abstraction cost and how it's mitigated.
- `validate_design.py` -- the completed reference implementation of the
  starter script (`../validate_design.py`), run against this folder's own
  `gpu_node_pool_interface.json` and `call_sites.json`.

## Run it

```bash
python -m py_compile validate_design.py
python validate_design.py gpu_node_pool_interface.json call_sites.json
```

## Expected output

```
=== Interface lint ===
  clean -- no structural issues found

=== Call site checks ===
--- research_pool: VALID ---
  (all checks passed)
--- finetuning_pool: VALID ---
  (all checks passed)
--- batch_inference_pool: VALID ---
  (all checks passed)

3/3 call sites valid
```

A correct design plus correct call sites should always print zero lint
issues and every call site valid -- that's the whole point of building the
validator alongside the design: it's a mechanical check that your
interface is internally consistent (no variable that's both required and
carries a default, no enum-like variable missing its `validation` block)
and that your own example call sites actually satisfy the interface you
designed, not just a design you're asserting is correct by eye.

**Note:** as with the rest of this program's exercises, there is no real
Terraform binary or cloud account involved -- this is a pure, offline
structural check of the JSON design artifacts above.
