# Cloud Acceptance Report (V2.3.4)

**Status:** **PASSED (4/4 Cold-Cache & 4/4 Warm-Cache)**
**Workflow:** `.github/workflows/daily_fact_engine.yml` on branch `v2.3-editorial-intelligence`
**Inputs:** `dry_run=true`, `strict_eval=true`, `publish_time_ist="17:00"`

## 1. Cold-Cache Run (`48335426209`)
- **URL:** https://github.com/Neeln11/Sanchar_agent/actions/runs/48335426209
- **Commit SHA:** `f36049632f76`
- **Cache Behavior:** Genuine cache miss; populated `hf-models-v234-Linux-indicf5-conformer` (`3,542.8 MB` saved, `3.8G` uncompressed)
- **Timings:** Queue `5s` | Deps `69s` | Orchestrator `19m 22.01s` | Total Job `21m 11s`
- **Peak RSS:** `3,703,492 KB` (`3.53 GB`)
- **Slots:** `4/4 PASSED` (`INTL_TOP5` 96, `INDIA_TOP5_1` 94, `INDIA_TOP5_2` 95, `FREE_AI_TOOL` 95)
- **Security/Cleanup:** `REF_VOICE_CLEANUP_VERIFIED_ABSENT`, artifact `5,762,056` bytes (`ID 6302334835`), zero state mutations

## 2. Warm-Cache Run (`48372597682`)
- **URL:** https://github.com/Neeln11/Sanchar_agent/actions/runs/48372597682
- **Commit SHA:** `58fd7ce6b372`
- **Cache Behavior:** `Cache restored from key: hf-models-v234-Linux-indicf5-conformer` in `39s` (plus pip cache restored)
- **Timings:** Queue `5s` | System Deps `17s` | Python Deps `56s` | Orchestrator `22m 48.77s` | Total Job `25m 01s`
- **Peak RSS:** `3,663,536 KB` (`3.49 GB`), CPU `319%`
- **Slots:** `4/4 PASSED` (`INTL_TOP5` 94, `INDIA_TOP5_1` 96, `INDIA_TOP5_2` 95, `FREE_AI_TOOL` 96), `100.0%` eval coverage
- **Security/Cleanup:** `REF_VOICE_CLEANUP_VERIFIED_ABSENT`, artifact `5,795,052` bytes (`ID 16322021699`), `Save used_headlines.json & upload_state.json` skipped

## 3. Fixes Validated During Cloud Acceptance
1. `acoustic_validator.py` (`1754754`): Stopped falling back to `_extract_numbers(exp_clean)` when `numerical_manifest` is empty (`[]`), preventing false failures on non-quantitative `"एक"` (`"में से एक"`).
2. `llm_client.py` & `acoustic_validator.py` (`58fd7ce`): Granted the last LLM fallback provider (`gemini`) the full remaining global budget when primary (`groq`) is in cooldown, and added `IndicConformer` CTC fallback check on `tmp_mixed_wav` when RNNT returns empty on mixed BGM audio.
