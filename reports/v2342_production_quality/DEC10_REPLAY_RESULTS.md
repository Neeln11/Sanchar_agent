# December 10, 2026 Replay Results (V2.3.4.2)

## 1. Summary
All four December 10, 2026 production artifacts (`art_48461142443` `INTL_TOP5`, `art_48492117438` `INDIA_TOP5_1`, `art_48541277660` `INDIA_TOP5_2`, `art_48578083013` `FREE_AI_TOOL`) were re-evaluated under the V2.3.4.2 quality gate (`require_mandatory_eval=True`).

**Result:** V2.3.4.2 **rejects 4/4** of the original defective December 10 artifacts (`v2342_on_orig = False` for all four), including both Shorts that had falsely passed V2.3.4.1 (`DAILY_20261210_01_INTL_TOP5` and `DAILY_20261210_04_FREE_AI_TOOL`).

## 2. Per-Episode Findings

| Episode ID | Orig V2.3.4.1 | V2.3.4.2 on Original Artifact | Key Defects Caught by V2.3.4.2 |
|---|---|---|---|
| `DAILY_20261210_01_INTL_TOP5` | `PASSED` | **`FAILED`** | Unsanitized `tts_hi` (`bbc.com` / English), `Entity/role inconsistency (Senator vs Secretary of State)`, `Acoustic narration mismatch` |
| `DAILY_20261210_02_INDIA_TOP5_1` | `PASSED` (stale `quality_reports.json`) | **`FAILED`** | `Acoustic narration mismatch`, `LLM factual consistency 2/5 < 4/5`, `LLM editorial originality 2/5 < 3/5`, `LLM hook quality 2/5 < 3/5` |
| `DAILY_20261210_03_INDIA_TOP5_2` | `PASSED` (stale `quality_reports.json`) | **`FAILED`** | `Acoustic narration mismatch` (`17 मिलियन` / `इजय एयर`) |
| `DAILY_20261210_04_FREE_AI_TOOL` | `PASSED` | **`FAILED`** | Unsanitized raw English in `tts_hi` (`Unlimited local usage...`), `Diagnostic text or raw URL leaked into visual/spoken spec`, `Acoustic narration mismatch` (`खुद का या`) |

## 3. Sanitized Audio & Visual Replay (`INTL_TOP5` & `FREE_AI_TOOL`)
When `DAILY_20261210_01_INTL_TOP5` and `DAILY_20261210_04_FREE_AI_TOOL` were re-synthesized with `sanitize_tts_hindi()` applied to `phrases` and rendered into `Viral_Clips/Auto_Daily_Shorts/replay_dec10/`:
- **Acoustic verification switched from `FAILED` to `PASSED`** on both re-rendered videos (`DAILY_20261210_01_INTL_TOP5_REPLAY.mp4`, `21.24s`; `DAILY_20261210_04_FREE_AI_TOOL_REPLAY.mp4`, `22.42s`).
- Visual/spec gates still intentionally blocked the un-regenerated old JSON specs because the old December 10 `v2_episode_1.json` files retained `Senator` vs `Secretary of State` in `INTL_TOP5` and `"Official docs check (HTTP 200"` in `FREE_AI_TOOL` `scenes[0].heading`.
- Inspecting the generated contact sheets (`*_REPLAY_contact_sheet.jpg`) also confirmed that old `v2_episode_1.json` text fields had pre-sliced strings (`has accused Uk`, `Marco Rubi`), confirming why fresh script + bundle generation via `daily_orchestrator.py` (using `smart_trim` and `fit_text_word`) is verified separately in the two fresh 4-slot local acceptance batches.
