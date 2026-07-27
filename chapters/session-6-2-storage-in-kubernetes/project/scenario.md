# Project Scenario: A Small Distributed Vector Database

## The situation

Your ML platform team needs to run `vecdb`, a small distributed vector
database, on Kubernetes. `vecdb` shards its index across its replicas — each
node owns a distinct slice of the vector index on its own local disk, and the
nodes gossip with each other to know who owns what. This is architecturally
identical to the `vector-db` example from this session's lesson, but this
project asks you to design the whole thing yourself, including the parts the
lesson's worked example didn't have to cover: scaling, reclaim policy, and
what a Deployment-shaped mistake would actually look like in production.

## Hard requirements

- **Three replicas**, each needing **its own persistent, exclusive volume**
  (50Gi, fast SSD) that is not shared with any other replica and is never
  read or written by more than one replica at a time.
- A restarted or rescheduled replica **must reattach to its own previous
  volume** — `vecdb-1` restarting must never come back with `vecdb-0`'s
  shard, and must never come back with an empty disk if its own shard
  already existed.
- Each replica needs a **stable network identity** — the other replicas (and
  a small internal admin tool) need to reach `vecdb-0`, `vecdb-1`, and
  `vecdb-2` at predictable, individual addresses, not through a single
  load-balanced Service that could route a request to any replica.
- Replicas should come up **in order** (`vecdb-0` before `vecdb-1` before
  `vecdb-2`) on a fresh cluster bring-up, since `vecdb-0` is where the
  cluster's initial shard-ownership metadata gets bootstrapped.

## Questions this project expects you to answer, not just manifests to write

1. **Which Kubernetes object type gives you all four hard requirements
   above, and which specific field is responsible for each one?** (Hint: no
   single field does all four — map each requirement to the exact YAML
   field that satisfies it.)
2. **What StorageClass and access mode should back each replica's volume,
   and why is this a different answer than the shared training dataset from
   this session's lesson and Core exercise?**
3. **What happens to `data-vecdb-2`'s PVC if you scale the StatefulSet down
   from 3 replicas to 2, and then back up to 3?** This is a real, commonly
   surprising StatefulSet behavior that this project specifically wants you
   to reason through and verify against the Kubernetes documentation, not
   guess at.
4. **What would go wrong, concretely, if someone "simplified" this design
   into a 3-replica Deployment with a single shared PVC instead?** Be
   specific about which of the four hard requirements above breaks, and how.

## How to use these files

Read this scenario in full (you just did). Then open
[`manifests-template.yaml`](manifests-template.yaml) and fill in the four
`TODO` comments — a headless Service and a StatefulSet with a
`volumeClaimTemplate`. Compare against [`solution.md`](solution.md) once
you've made a genuine attempt — it includes the full reasoning for all four
numbered questions above, not just the finished manifests.
