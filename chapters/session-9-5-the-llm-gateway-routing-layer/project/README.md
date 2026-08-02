# Project README: Cache-Threshold and Quota-Exhaustion Policy

## Files

- `scenario.md` — the two pieces of data this project is built around: a
  team's quota state partway through its window, and a semantic-cache log
  showing similarity scores don't cleanly separate safe matches from unsafe
  ones. Read this first.
- `gateway_state.json` — `growth` team's quota snapshot (2,800/5,000 tokens
  used) and the pending request that would exceed budget.
- `semantic_cache_log.json` — eight real (new prompt, cached prompt) pairs
  with similarity scores and a ground-truth correctness column.
- `policy-worksheet.md` — the file you complete: a quota-exhaustion response
  policy (Part 1), a semantic-cache threshold policy (Part 2), and how the
  two connect (Part 3).
- `policy-solution.md` — full reasoning and a model policy, once you've made
  a genuine attempt at the worksheet.

## How to work through it

1. Read `scenario.md` in full, including both the quota snapshot and all
   eight rows of the cache log.
2. Look at `semantic_cache_log.json` yourself and check the claim in
   `scenario.md`: does any single similarity threshold cleanly separate the
   four safe matches from the four unsafe ones? (It doesn't — that's the
   point.)
3. Fill in every `___FILL_ME___` in `policy-worksheet.md` — all three parts.
4. Compare against `policy-solution.md` — it's full reasoning, not just a
   finished policy, and the comparison itself (where did your reasoning
   agree or disagree, and why) is the actual learning outcome.

## Verifying the data

```
python -c "import json; json.load(open('gateway_state.json')); json.load(open('semantic_cache_log.json'))"
python -c "
import json
log = json.load(open('semantic_cache_log.json'))
safe = [r['similarity_score'] for r in log if r['would_cached_answer_actually_be_correct']]
unsafe = [r['similarity_score'] for r in log if not r['would_cached_answer_actually_be_correct']]
print('safe scores:  ', sorted(safe))
print('unsafe scores:', sorted(unsafe))
print('max unsafe >= min safe overlap:', max(unsafe) >= min(safe))
"
```

The second command confirms the scenario's central claim directly: the
highest unsafe similarity score and the lowest safe similarity score
overlap, which is why no single threshold value can be picked from this
data alone without also either serving a wrong answer or throwing away a
safe cache hit.
