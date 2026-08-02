# Game-Day Worksheet: `answer-svc`'s Heavier Rollback Path

Fill in every `___FILL_ME___` below with your own reasoning. Compare
against `gameday-solution.md` once you've made a genuine attempt.

## Part 1 — Design the game-day experiment itself

Using the lesson's four requirements for chaos engineering done properly
(defined blast radius, rollback plan, staging before production, humans
watching with authority to abort), design the actual experiment:

1. **What failure will you inject, precisely?** ___FILL_ME___
   (Be specific — "promote a bad checkpoint" is not precise enough; name
   exactly what triggers the rollback path you want to exercise.)
2. **Blast radius — what's explicitly allowed to be affected, and what is
   explicitly not?** ___FILL_ME___
3. **Where does this run first, and why?** ___FILL_ME___
4. **Who is watching, and what specific authority and mechanism do they
   have to abort?** ___FILL_ME___
5. **What is the experiment's own rollback plan — if the game day itself
   goes worse than expected, how does the team get back to a known-good
   state?** ___FILL_ME___

## Part 2 — What to observe and what "success" means

1. **What, specifically, will you measure during the experiment?**
   ___FILL_ME___ (Think about more than just "did the rollback work" —
   what about detection and escalation should this game day also be
   testing, given the scenario's on-call and dashboard gaps?)
2. **What does "success" mean for this exercise?** Is success "the
   rollback completed with no user-facing impact," or is it something
   else entirely, given that this is a *rehearsal*, not a real incident?
   ___FILL_ME___
3. **What existing gaps from the scenario (dashboard, runbook, on-call)
   would you specifically expect this game day to surface, based on what's
   already known to be missing?** ___FILL_ME___

## Part 3 — The runbook update

Given what the game day is expected to reveal, draft the specific sections
a real `answer-svc-model-rollback.md` runbook should contain that the
current generic runbook doesn't:

1. **What should the runbook say about expected duration, and how should
   it phrase that so an on-call engineer doesn't panic mid-rollback
   thinking something is broken when it's actually just slow?**
   ___FILL_ME___
2. **What decision should the runbook document regarding a warm standby —
   should the team build one, and what would have to be true about the
   verified number and the service's SLOs (Session 10.3) for that decision
   to go one way or the other?** ___FILL_ME___
3. **What should the runbook say to do if the rollback doesn't actually
   fix the problem — i.e., the new checkpoint reloads successfully but
   output quality is still bad?** ___FILL_ME___
