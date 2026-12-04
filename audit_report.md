# Phase 1 — Repository & Video Audit Report (`The Fact Engine` V1 → V2)

**Audit Date:** December 4, 2026  
**Branch:** `v2-editorial-upgrade` (branched from `main` at `91da438`)  
**Inspected Files:**
- `daily_orchestrator.py`, `auto_news_engine.py`, `generate_bgm.py`, `youtube_uploader.py`, `meta_uploader.py`, `requirements.txt`, `.github/workflows/daily_fact_engine.yml`, `Viral_Clips/Metadata/used_headlines.json`

**Inspected Local Renders & Metadata:**
- `DAILY_20261204_01_INTL_TOP5.mp4` (`48.90s`, `1080×1920`, `30fps`, `-14.8 LUFS`, `-0.9 dBFS`)
- `DAILY_20261204_02_INDIA_TOP5_1.mp4` (`59.27s`, `1080×1920`, `30fps`, `-14.7 LUFS`, `-0.7 dBFS`)
- `DAILY_20261204_03_INDIA_TOP5_2.mp4` (`52.23s`, `1080×1920`, `30fps`, `-14.8 LUFS`, `-0.8 dBFS`)
- `DAILY_20261204_04_FREE_AI_TOOL.mp4` (`57.63s`, `1080×1920`, `30fps`, `-14.8 LUFS`, `-0.9 dBFS`)
- Frame captures inspected at `t=1.0s` and `t=12.0s` for Slots 1 and 4.

---

## 1. Confirmed Bugs (Observed Directly in Files & Rendered MP4s)

| # | Severity | Area | Evidence & Timestamp | Root Cause |
|---|----------|------|----------------------|------------|
| 1 | **Critical** | **Text Truncation & Mid-Word Cutting** | `DAILY_20261204_01_INTL_TOP5.mp4` (`t=1.0s`): Heading & `ALERT_BREAKING` show `"NUMBER OF BILLIONAIRES HITS"` (incomplete). `DAILY_20261204_04_FREE_AI_TOOL.mp4` (`t=1.0s`, `t=12.0s`): `"JELLYFISH ALTERNATIVES A"` and `"OPEN JELLYFISH ALTERNAT"`. | Hard character slicing (`[:24]`, `[:18]`, `[:32]`) without bounding-box text measurement or word-safe wrapping. |
| 2 | **Critical** | **Unverified Free AI Tool Claims** | `DAILY_20261204_04_FREE_AI_TOOL.mp4` (`t=1.0s`): Extracted `"JELLYFISH ALTERNATIVES A"` (`quesma.com`) from an RSS headline and labeled it `RS 0 FREE`, `NO CARD`, `NEW MARKET LAUNCH` without verifying pricing/docs. | `pick_live_free_ai_tool()` parsed raw RSS titles without checking official pricing/docs or verifying free-tier limits. |
| 3 | **High** | **Redundant Triple Text Repetition** | `DAILY_20261204_01_INTL_TOP5.mp4` (`t=1.0s`, `t=12.0s`): Scene heading, center `ALERT_BREAKING` card, and kinetic caption all display the exact same headline text. | `build_top5_news_episode()` passes the same headline string to heading, card body, and captions instead of distinct headline / context / payoff. |
| 4 | **High** | **English Word Highlight Desync** | `DAILY_20261204_01_INTL_TOP5.mp4` (`t=12.0s`): Kinetic caption linearly highlights English words (`prog * len(words)`) while Hindi narration has a completely different word order. | `draw_scene_frame()` assumes 1:1 linear mapping between Hindi TTS duration and English word index. |
| 5 | **High** | **Silent Upload Failures & Non-Verified `--check`** | GitHub Actions Run `#5` (`2026-12-04T11:31Z`) reported `conclusion: success`, yet `daily_orchestrator.py` ignores `youtube_uploader.py` non-zero exit codes. | `daily_orchestrator.py` logs `up.stderr` and continues with exit code `0`; no upload state/ID checkpointing. |
| 6 | **Medium** | **Audio Upsampled to 96 kHz & Static BGM** | `ffprobe` on all 4 MP4s shows `96000 Hz, mono` AAC (from `loudnorm` internal upsampling); `generate_bgm.py` lacks fade-in/out and dynamic voice ducking. | FFmpeg command omits `-ar 48000` after `loudnorm` and uses fixed `volume=0.18` instead of `sidechaincompress` ducking. |
| 7 | **Medium** | **Visual Clutter & Competing Elements** | `audit_0_1.0.jpg` / `audit_1_12.0.jpg`: Floating background dots cross over pills and captions; `hook_banner` flashes at `t=0..2.8s` above the header pill then vanishes. | Random particles have no safe-zone exclusion; 25 themes & 20 transitions rotate randomly without category consistency. |
| 8 | **Medium** | **Weak Opening Hook** | `daily_episode_1.json` (`0.0s–2.5s`): Starts with `"आज दिसंबर 04, 2026 की पांच बड़ी खबरें। पहली बड़ी खबर..."` instead of an immediate curiosity/value hook. | Static boilerplate intro template in `build_top5_news_episode()`. |

---

## 2. Proposed Architectural & Quality Improvements (V2)
1. **Editorial Smart Brain (`content_brain.py` + `daily_orchestrator.py`):**
   - Weighted 7-factor editorial scoring (Importance 20%, Relevance 20%, Curiosity 15%, Freshness 15%, Source Reliability 15%, Visual Potential 10%, Originality 5%).
   - Optional Gemini / Groq API enhancement (via env vars `GEMINI_API_KEY` / `GROQ_API_KEY` if present) with deterministic offline/RSS fallback so zero paid subscription is required.
   - Freshness (<24h preferred), primary-source cross-checking, and event-level semantic fingerprint deduplication (`used_headlines.json` with follow-up allowance).
2. **4 Consistent Signature Visual Identities (`auto_news_engine.py`):**
   - **International News:** Premium Navy & Electric Blue
   - **India National News:** Dark Editorial with Saffron Accents
   - **Business & Tech:** Matte Black with Emerald Accents
   - **Free AI Tool:** Deep Indigo & Lavender
   - Strict safe-zones for YouTube Shorts & Instagram Reels UI overlays, `ImageDraw` bounding-box measurement (zero clipping), optional EngineCore mascot, and semantic scene selection (no fake quantitative charts).
3. **Hindi Narration & Semantic English Caption Alignment:**
   - Reusable pronunciation dictionary (`pronunciation_dict.json` / module), punctuation-aware pauses, actual audio duration driving scene timing, phrase-level semantic 3–7 word English caption chunks + `.srt` export.
4. **Audio Mixing & Dynamic Ducking (`generate_bgm.py` + `auto_news_engine.py`):**
   - Smooth BGM fade-in/out, `sidechaincompress` voice ducking, `-ar 48000`, `loudnorm=I=-14:TP=-1.0:LRA=9`, and restrained transition SFX.
5. **Mandatory Automated Quality Gate (`quality_gate.py`):**
   - Scores every video out of 100 (threshold `85/100`), blocks critical factual/technical/copyright/overflow/clipping failures, auto-retries up to 3 times, and skips publishing rather than uploading broken videos.
6. **Analytics Feedback Loop (`analytics_tracker.py`) + Cloud Reliability:**
   - Optional YouTube Analytics API + manual Studio CSV import, structured upload state (`upload_state.json`) to prevent duplicates, concurrency protection, dependency caching, and dry-run artifact support.
