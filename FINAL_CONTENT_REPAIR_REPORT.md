# The Fact Engine V2.3.1 — Final Content Repair & Strict Acceptance Report

## 1. Executive Summary

All four daily categories (`INTL_TOP5`, `INDIA_TOP5_1`, `INDIA_TOP5_2`, `FREE_AI_TOOL`) planned cleanly, rendered on Attempt 1/3, and passed all deterministic, acoustic, and structured LLM evaluations during the strict local dry-run (`python -m dotenv -f .env run --override -- python -u daily_orchestrator.py --dry-run --strict-eval`).

- **Execution Duration**: **3m 52s** (`15:45:19` → `15:49:11`)
- **Public Uploads**: **0**
- **Production State Mutations**: **0** (`upload_state.json`, `used_headlines.json`, `content_history.json`, `performance_history.json` unchanged)
- **LLM Usage**: `28` total requests (`groq`: `28` requests, `23` successes, `5` transient `429` rate-limits handled cleanly via retry/model fallback from `openai/gpt-oss-120b` → `openai/gpt-oss-20b`).

---

## 2. Root Causes Resolved

1. **Task 1 — `INDIA_TOP5_1` Dangling Sentence & Repeated Identical Retries**:
   - `verify_claim_against_evidence()` sliced `best_sent[:220]` mid-clause, leaving dangling trailing words (`"just 10 days for"`), and `build_news_presenter_script()` concatenated it without completeness validation.
   - `translate_en_to_hi()` previously allowed `openai/gpt-oss-120b` to expand a single hook sentence into a 180-word monologue, creating `>12s` SRT cues.
   - **Fix**: Replaced raw slicing with `smart_trim(best_sent, 220)`, added `validate_and_repair_episode_spec()` pre-render and post-gate repair, added `spec_content_hash()` to abort identical retries (`ABORT_IDENTICAL_RETRY`), and enforced 1-sentence <=22-word translation bounds in `translate_en_to_hi()`.

2. **Task 2 — Missing `INDIA_TOP5_2` Category**:
   - `extract_article_evidence()` previously scanned raw page HTML for `PAYWALL_MARKERS` before extracting `<article>` / JSON-LD text, causing 18 free Indian business articles (`thehindu.com/business`, `livemint.com`, `economictimes.indiatimes.com`, `inc42.com`) to be misclassified as `paywall_detected`.
   - **Fix**: Moved paywall detection *after* sentence extraction (`len(sents) < 2 and paywall_marker`), added alternative business/tech RSS feeds (`INDIA_BIZ_ALT_FEEDS`), and generated [`CATEGORY_PLANNING_REPORT.json`](file:///d:/GTA%206/CATEGORY_PLANNING_REPORT.json) requiring all 4 categories (`all_four_planned: true`).

3. **Task 3 — Provider Optimization (`groq` Primary + Cooldowns + Dead-Model Cache)**:
   - Defaulted `LLM_PRIMARY_PROVIDER=groq`, `GROQ_MODEL=openai/gpt-oss-120b`, `GEMINI_MODEL=gemini-flash-lite-latest`.
   - Added `_DEAD_MODELS` permanent failure caching (`404` / `INCOMPATIBLE_MODEL`), `_PROVIDER_COOLDOWN_UNTIL` bounded rate-limit cooldowns, and `get_llm_usage_stats()` request telemetry.

---

## 3. Strict Local Validation Results (December 6, 2026)

| Episode | Passed | Score | Coverage | `mandatory_eval_complete` | LLM Eval (`provider` / `model`) | Acoustic STT | Critical Failures |
| :--- | :---: | :---: | :---: | :---: | :--- | :--- | :---: |
| `DAILY_20261206_01_INTL_TOP5` | `true` | **91/100** | **100.0%** | `true` | `EVALUATED` (`groq` / `openai/gpt-oss-20b`) | `EVALUATED` | `[]` |
| `DAILY_20261206_02_INDIA_TOP5_1` | `true` | **89/100** | **100.0%** | `true` | `EVALUATED` (`groq` / `openai/gpt-oss-20b`) | `EVALUATED` | `[]` |
| `DAILY_20261206_03_INDIA_TOP5_2` | `true` | **95/100** | **100.0%** | `true` | `EVALUATED` (`groq` / `openai/gpt-oss-20b`) | `EVALUATED` | `[]` |
| `DAILY_20261206_04_FREE_AI_TOOL` | `true` | **92/100** | **100.0%** | `true` | `EVALUATED` (`groq` / `openai/gpt-oss-20b`) | `EVALUATED` | `[]` |

All four MP4s (`1080x1920@30fps`, `h264`/`aac` `48000 Hz`, `27.23s`–`33.67s`) and SRT files were verified on disk and visually inspected via contact sheet.

---

## 4. Next Step

Run a strict GitHub Actions cloud dry-run on branch `v2.3-editorial-intelligence` (`dry_run: true`, `strict_eval: true`, `publish_time_ist: 17:00`) as final production acceptance before merging to `main`.
