# Stage 1 — Semantic Originality & Deduplication Report

Implemented in `stage1_agents.check_semantic_originality()`:
- Prevents identical `(subject_key, angle_key)` repeats within configurable cooldown windows (`cooldown_days=30`).
- Rejects reworded duplicate topics using token Jaccard similarity (`>= 0.65`).
- Allows revisiting a subject only when a genuinely distinct, evidence-supported `angle_key` is provided.
- Verified in `run_stage1_tests.py::test_06_topic_dedup_and_fv04_verb_fix` and across all 6 Stage 1 pilot episodes (`6/6 ORIGINAL`).
