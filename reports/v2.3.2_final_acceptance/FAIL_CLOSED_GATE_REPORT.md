# V2.3.2 Fail-Closed Quality Gate Report

Implemented in [`quality_gate.py`](file:///d:/GTA%206/quality_gate.py):
- Explicit gate states: `PASSED`, `FAILED`, `INCONCLUSIVE`, `NOT_EVALUATED`, `REPAIR_REQUIRED`, `MANUAL_REVIEW_REQUIRED`.
- Independent mandatory gates (cannot be overridden by `score >= 85`):
  - `overall_score >= 85`
  - `mandatory_eval_complete == True` (100% coverage under `--strict-eval` / production)
  - `llm_eval.factual_consistency_0_5 >= 4`
  - `llm_eval.storytelling_0_5 >= 3`
  - `llm_eval.editorial_originality_0_5 >= 3`
  - `llm_eval.hook_engagement_0_5 >= 3`
  - `acoustic.verdict == "PASSED"` (`INCONCLUSIVE` blocks publication and caps acoustic STT points at `1/3`)
  - Single-story or verified thematic relationship (`thematic_relationship_verified`)
  - Complete supporting evidence (`len >= 24`, no `...` / `…`) and `0.0 <= relevance_score, confidence <= 1.0`.

Verified in strict local dry run: `DAILY_20261206_01_INTL_TOP5` (`92/100`), `DAILY_20261206_02_INDIA_TOP5_1` (`92/100`), and `DAILY_20261206_03_INDIA_TOP5_2` (`92/100`) were **blocked** (`INCONCLUSIVE` / `REPAIR_REQUIRED`) despite scores `>= 85`, while `DAILY_20261206_04_FREE_AI_TOOL` (`95/100`, `critical_failures: []`, `acoustic: PASSED`, `llm_eval: EVALUATED`) **passed**.
