# Stage 1 — Hindi Script Quality Report

- Reuses Stage 0.2.1 `hindi_language_gate.validate_all_transformation_boundaries()` + `validate_claim_semantics()` + `config/hindi_pronunciation_lexicon.json` (`1.0.0`).
- Every Stage 1 candidate generates >=5 candidate hooks (`stage1_agents.generate_candidate_hooks()`) and selects the highest-scoring grammatical, anti-clickbait hook.
- Separates `factual_script`, `display_hi`, `narration_hi`, `tts_hi`, and `captions_hi` with idempotency and boundary SHA-256 verification.
- Includes `चलाया`/`हटाया` fix for `fv04` and airfare qualifier precision (`पिछले साल की इसी अवधि की तुलना में लगभग छप्पन प्रतिशत`).
