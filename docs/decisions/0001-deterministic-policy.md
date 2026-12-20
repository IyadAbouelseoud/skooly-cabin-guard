# 0001: Deterministic, model-agnostic decision policy

**Status:** accepted · **Date:** 2026-12-20

**Context.** The model will change (built-in brick, Edge Impulse int8/float32). Judges and the safety case need
behaviour that can be tested exhaustively.

**Decision.** The detector only reports boxes and scores. `policy.decide()` is a pure function of the evidence
and `policy.json`. No LLM, no randomness, no network in the safety path.

**Consequences.** Every rule has a unit test and a scenario. Swapping the model needs no policy change, only
recalibration of thresholds.
