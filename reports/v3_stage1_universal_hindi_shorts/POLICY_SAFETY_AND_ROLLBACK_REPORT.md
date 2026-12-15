# Stage 1 — Policy Safety & Rollback Report

Implemented in `contextual_bandit.py`:
- **Hard Quality Constraints:** `select_action()` filters out any candidate with `gates_passed=False` before scoring; failing candidates cannot be selected regardless of predicted reward.
- **Immutable Safety Boundaries:** Learning policy operates only on pre-approved discrete strategy arms in `SHADOW_MODE`; it cannot modify source code, quality thresholds, validation rules, security, credentials, billing, or reward definitions.
- **Persistence & Rollback:** `LinUCBContextualBandit.save()` / `.load()` persists versioned policy matrices (`state/stage1_rl/policies/<version>.json`) enabling instant deterministic rollback.
- **Activation Gate (`check_learning_activation_readiness()`):** Requires >=60 mature (`>=72h`) complete observations, >=10 samples per arm, lower-bound lift over baseline, and explicit `owner_approved=True` (30 days alone never auto-activates live learning).
