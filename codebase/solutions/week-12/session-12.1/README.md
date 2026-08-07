# Solution: Model Registry Auditor

This mirrors [`chapters/session-12-1-the-model-lifecycle-end-to-end/exercises/solution/`](../../../chapters/session-12-1-the-model-lifecycle-end-to-end/exercises/solution/)
— see that directory's `README.md` for the full function-by-function and
finding-by-finding reasoning.

## Quick verification

```
python -m py_compile model_registry_audit.py
python model_registry_audit.py model_registry.json deployment_log.json
```

Expected: 2 orphaned deployments (`legacy-pricing-model` — stage mismatch;
`ghost-model-v9` — no registry entry at all), 3 stale champions
(`eta-predictor`, `fraud-risk-scorer`, `customer-churn-model`), 1 missing
lineage (`fraud-risk-scorer` — also a stale champion, since the two checks
are independent), for a total of 6 flagged issues.
