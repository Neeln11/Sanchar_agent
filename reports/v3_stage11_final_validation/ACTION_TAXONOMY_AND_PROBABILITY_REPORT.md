# Stage 1.1 — Action Taxonomy & Selection Probability Report

- **Canonical Action Taxonomy (`contextual_bandit.CANONICAL_HOOK_TYPES`):** Unified 5-arm space (`curiosity_question`, `surprising_fact`, `contrast_lead`, `mystery_lead`, `metric_lead`) mapped consistently across `stage1_agents.py`, `FixedBaselinePolicy`, `MultiArmedBanditBaseline`, `LinUCBContextualBandit`, and `run_stage11_learning_benchmark.py` via `canonicalize_hook_type()`.
- **Probability & Shadow-Policy Correctness:**
  - `FixedBaselinePolicy`: deterministic `action_probability = 1.0`.
  - `LinUCBContextualBandit`: deterministic ridge UCB with uniform tie-breaking (`action_probability = 1.0 / len(tied)` — e.g. `0.2` when all 5 arms tie at cold start). Never fabricates stochastic exploration probabilities.
  - `rl_data_store` records `executed_policy` separately from `shadow_recommendation` (`SHADOW_MODE`) and never assigns executed rewards to unexecuted shadow actions.
