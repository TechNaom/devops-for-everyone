# Rollout Worksheet: Showback-to-Chargeback for `ml-shared-gpu`

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `rollout-solution.md` once you've made a genuine attempt.

## Part 1 — Fix attribution before anything else

1. **What has to change about how jobs are submitted before any dashboard
   or billing model can work at all?** ___FILL_ME___ (Think about the
   missing `feature`/`job-purpose` label and the 30% of jobs with no
   `team` label — a dashboard built on top of incomplete data will just
   be a prettier version of the same blind spot.)
2. **How do you handle the 30% of jobs that currently carry no team label
   — retroactively for historical data, and going forward for new jobs?**
   ___FILL_ME___
3. **What specific, measurable accuracy bar would you require before
   trusting this data for showback, and what's a stricter bar you'd
   require before trusting it for chargeback?** ___FILL_ME___ (These
   should be different numbers — showback tolerates more noise than
   chargeback should.)

## Part 2 — Design the showback phase

1. **What does each team's showback dashboard actually show, at minimum?**
   ___FILL_ME___ (Beyond a raw dollar total — think about what this
   session's Core exercise's per-feature breakdown and anomaly flag would
   add here.)
2. **`agents-platform` and `growth-experiments` run bursty, experimental
   workloads and have said cost spikes are an expected part of that work.
   Does a single anomaly threshold (like the Core exercise's 4x-median
   check) applied uniformly across all six teams make sense here, or does
   this scenario call for something different for these two teams
   specifically?** ___FILL_ME___
3. **How long should this cluster stay in showback-only before chargeback
   is even considered, and what would you be watching for during that
   window to decide it's ready?** ___FILL_ME___

## Part 3 — The chargeback transition

1. **What specific, disclosed criteria would justify moving from showback
   to chargeback for this cluster?** ___FILL_ME___ (Tie this to the
   accuracy bar from Part 1, question 3 — chargeback shouldn't happen just
   because leadership wants it to, on a schedule disconnected from whether
   the data actually supports it.)
2. **How do you handle genuinely shared costs that can't be cleanly
   attributed to one team — cluster overhead, idle reserved capacity not
   currently in use by anyone?** ___FILL_ME___
3. **A team disputes a chargeback line item, arguing a job was
   misattributed to them. What's the actual resolution process — who
   adjudicates it, what evidence settles it, and what happens to the
   disputed dollar amount while it's being resolved?** ___FILL_ME___
4. **What happens to `fraud-detection`'s and the two bursty teams'
   chargeback model differently, if anything, given how differently their
   usage patterns actually look?** ___FILL_ME___
