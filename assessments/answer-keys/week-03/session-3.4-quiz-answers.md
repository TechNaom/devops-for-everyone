# Session 3.4 Quiz — Answer Key

## 1. Multiple choice

**Answer: B**

Real data versioning ties a content hash or explicit version tag to each training/evaluation run, so "dataset version X" is a specific, immutable snapshot forever. A shared drive updated on some rough schedule tells you where to look, not which exact bytes produced a given model — and it can keep changing underneath a running pipeline with no way to pin a stable reference. (A) mistakes location tracking for version tracking; (C) misses the actual problem; (D) is wrong — data versioning is a distinct, necessary practice alongside code versioning, not a redundant one.

## 2. Multiple choice

**Answer: B**

An absolute floor alone only catches candidates that are bad in isolation. It says nothing about whether a candidate represents a step backward from what's already in production — a model at 90% clears a 75% floor comfortably while still being a real regression from a production model at 95%. Real gates need both the floor and the regression check; each catches a failure the other misses. (A) and (C) are both wrong for the same reason; (D) mischaracterizes what a floor does.

## 3. Short answer

**Model answer:** A regression check is only a valid comparison if both the current run and the stored baseline it's being compared against were evaluated against the *same* golden dataset. If the golden dataset silently changes between the run that produced the recorded baseline (e.g., "85% accuracy") and the run being gated today — someone added or removed examples, refreshed stale entries — then the two accuracy numbers were computed against two different tests. A drop or gain in the score could be entirely explained by the dataset changing, not by the model getting better or worse, and the gate would be drawing a pass/fail conclusion from a comparison that isn't actually apples-to-apples.

**Grading guidance:** Full credit requires naming that the two numbers must come from the same pinned/versioned test to be comparable at all, not just restating "the dataset shouldn't change."

## 4. Short answer

**Model answer:** Pinning a random seed reduces non-determinism substantially but does not guarantee bit-for-bit identical results across re-runs. A real, well-known source of non-determinism that survives a fixed seed: GPU floating-point operations, particularly parallel reduction operations (e.g., summing across many GPU cores), can complete in a different execution order from run to run depending on hardware scheduling — and floating-point addition isn't strictly associative, so a different order of operations produces a small but real numerical difference in the final result. The honest claim is that a pinned run (code, data version, library versions, seed) produces extremely close, functionally comparable results — not identical ones, byte for byte.

**Grading guidance:** Full credit requires naming a specific real mechanism (GPU floating-point non-determinism / non-associativity, or an equivalent named parallel-operation cause), not just "computers are sometimes random."

## 5. Scenario

**Model answer:**

(a) The engineer is right that a training stage specifically is pointless overhead for their feature — if the component is a fixed prompt sent to a pretrained model with no weights changing on their side, there's nothing to train, and running a training stage anyway wastes time and adds a stage that can fail or flake for no real reason.

(b) The pipeline for that feature should skip the training stage entirely (a "train, or skip training if using a fixed prompt" branch), while keeping every other stage: the data version check for the golden evaluation dataset, evaluation of the current prompt against that golden set, and the gate on accuracy thresholds (absolute floor + regression check). The evaluation and gating logic doesn't depend on whether a training step happened — it only cares whether the candidate (trained model or fixed prompt) meets the bar on the golden set.

**Grading guidance:** Full credit requires recognizing that skipping training doesn't mean skipping the whole pipeline — evaluation and gating still apply to prompt-based components.

## 6. Multiple choice

**Answer: C**

Reproducibility requires code (already covered by the commit SHA in ordinary CI), plus the training data version, the pinned library/framework versions, and the random seed where one's used — all four together, recorded as artifact metadata, are what make "let's retrain and get a comparable result" an answerable question later. (A) and (B) are each missing pieces that matter; (D) contradicts the entire point of this session — training runs are more reproducible, not unreproducible, when this metadata is tracked.
