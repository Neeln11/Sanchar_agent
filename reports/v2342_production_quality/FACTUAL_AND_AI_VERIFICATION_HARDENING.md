# Factual & AI Tool Verification Hardening (V2.3.4.2)

## 1. Script & Evidence Grounding (`content_brain.py`)
- Tightened `generate_coherent_hindi_script()` and `validate_and_repair_episode_spec()` prompts to forbid inventing unverified details, unverified model names, investment advice, or role drift (`Senator` vs `Secretary of State`).
- Skipped diagnostic strings (`Official docs check`, `HTTP 200`) in `_repair_sentence_from_evidence()`.
- Updated `build_verified_ai_episode()` in `daily_orchestrator.py` to use natural Hindi limits (`hi_limits` / `translate_en_to_hi` + `sanitize_tts_hindi`) and the current `date_str`.

## 2. Quality Gate & State Persistence Hardening (`quality_gate.py`, `daily_orchestrator.py`)
- **Hard-Fail Gates:** Added deterministic `critical_failures` for leaked diagnostic strings (`official docs check`, `http 200`, `http://`, `https://`), unsanitized multi-word English or `स्रोत:` / `…` in `tts_hi`, and entity/role inconsistency (`Senator` vs `Secretary of State`).
- **Stale `RUNNING` State & Artifact Provenance Fix:** Fixed the `else: any_failure = True` indentation bug in `daily_orchestrator.py`, pushed `FAILED` slot reservations via `persist_durable_state()` before `sys.exit(1)`, and stamped `run_id`, `commit_sha`, `evaluated_at_utc`, `video_hash`, and `audio_hash` into `quality_reports.json` and `acoustic_validation.json`.
