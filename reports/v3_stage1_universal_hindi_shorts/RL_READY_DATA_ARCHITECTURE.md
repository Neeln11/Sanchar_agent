# Stage 1 — RL-Ready Data Architecture Report

Implemented in `rl_data_store.py`:
- **Decision Logs (`state/stage1_rl/rl_decisions.jsonl`):** Records `episode_id`, `policy_version`, `policy_mode` (`SHADOW_MODE` / `SIMULATION_MODE`), `selection_policy`, `exploration_status`, `action_probability`, `decision_timestamp_utc`, `random_seed`, pre-decision `context_features`, `selected_actions`, `eligible_alternatives`, `content_hash`, `execution_hash`, `model_version`, and `prompt_version`.
- **Leakage Prevention:** `validate_decision_record()` rejects any future analytics keys (`views`, `retention`, `computed_reward`, etc.) inside `context_features`.
- **Outcome Logs (`state/stage1_rl/rl_outcomes.jsonl`):** Records `PENDING` / `PARTIAL` / `COMPLETE` outcomes with `reward_completeness` and explicit `missing_metrics`; rejects non-null real rewards for `PENDING` / unpublished episodes.
