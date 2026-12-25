# Stage 1.1.1 — Feedback-Guided Script Revision Architecture

> **Clarification:** This controller is a deterministic, bounded, gate-driven script repair loop. It is **NOT** reinforcement learning and does not modify `contextual_bandit.py` or `reward_engine.py`.

## Core Module
- `script_revision_controller.py` — integrated directly into `autonomous_discovery.generate_autonomous_hindi_episode()`.
- Decouples LLM transport/JSON parsing (`llm_client.call_llm_structured(..., validator_fn=_json_only_validator)`) from content-gate evaluation so **a provider is NEVER marked unhealthy or cooled-down merely because a generated script failed a content gate**.

## Structured Error Schema
Every gate failure is converted into an actionable object containing:
- `error_code` (`DURATION_OUT_OF_WINDOW`, `TITLE_CONCEPT_MISSING`, `REPETITIVE_WORDING`, `INCOMPLETE_SENTENCE`, `GRAMMAR_MISMATCH`, `FORMATTING_LEAK`, or non-repairable `CRITICAL` code)
- `affected_sentence_id`
- `affected_claim_id`
- `expected_concept`
- `observed_text`
- `evidence_reference`
- `repair_instruction`
- `repairable` (`true`/`false`)
- `severity` (`MEDIUM`/`HIGH`/`CRITICAL`)

## Repair Flow
1. Deterministic fixes run first (`apply_deterministic_fixes`: Unicode cleanup, ellipsis/semicolon removal, terminal punctuation, `hindi_numeric_normalizer`).
2. Full mandatory validation runs (`evaluate_script_candidate`).
3. Non-repairable defects abort immediately (`NON_REPAIRABLE_DEFECT`).
4. Repairable defects generate a compact targeted revision prompt (`build_revision_prompt`) with at most `MAX_REVISIONS = 2` LLM revisions.
5. Every revised script passes ALL mandatory gates before TTS begins.

## Live Verification Result
- **Unit tests:** `12/12` PASSED (`run_stage111_revision_tests.py`).
- **Live integration:** `orig_replay_sparks` passed via **`PASSED_AFTER_REVISION_1`**, rendered to `orig_replay_sparks.mp4` (**`44.22s`**, acoustic **`PASSED`**).
