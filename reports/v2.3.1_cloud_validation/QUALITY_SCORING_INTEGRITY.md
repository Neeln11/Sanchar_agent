# Quality Scoring Integrity Report — V2.3.1 (`quality_gate.py`)

## Key Integrity Guarantees
1. **Zero Points for Unperformed Checks:**
   - `opening_hook_engagement` (`15` max) = `10` deterministic + `0..5` from `run_llm_editorial_review()` (`0/5` when `NOT_EVALUATED`).
   - `editorial_originality_storytelling` (`20` max) = `15` deterministic + `0..5` from `run_llm_editorial_review()` (`0/5` when `NOT_EVALUATED`).
   - `audio_and_captions` (`10` max) = `7` deterministic + `0..3` from `validate_rendered_audio()` (`0/3` when `NOT_EVALUATED`).
2. **Explicit Coverage & Completion Tracking:**
   - Every report outputs `evaluation_coverage_pct` (across 8 deterministic + 2 AI/acoustic checks) and `mandatory_eval_complete: bool`.
   - When `llm_review` is `NOT_EVALUATED` locally (`0/10` LLM pts), max possible score is capped at `90/100` (or `86/100` for single-source claims) rather than inflated `94–98/100`.
3. **Hard-Failure Gates:** Independent critical checks (`promo_text`, `incomplete_title`, `bn` audio lang, `RING_GAUGE >100%`, `arbitrary Q&A`, `cta_btn overflow`, `acoustic.critical_mismatch`) always reject publication regardless of score.
