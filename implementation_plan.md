# The Fact Engine V2 — Implementation Plan

## Architecture & Module Plan (Preserving Existing Repository)

| Module | Role in V2 | Key Upgrades |
|---|---|---|
| `content_brain.py` *(new helper)* | Editorial scoring, freshness, cross-checking, semantic fingerprinting, AI tool verification, optional Gemini/Groq script polish | Weighted 7-factor score, `<24h` timestamp preference, `used_headlines.json` event fingerprints, live URL/pricing verification for `FREE_AI_TOOL` |
| `pronunciation.py` *(new helper)* | Reusable Hindi TTS dictionary & phrase splitter | Brand/model/currency/date/acronym phonetics + punctuation-aware pause calculation |
| `quality_gate.py` *(new helper)* | Mandatory pre-upload validator & 100-point scorer | Checks `1080×1920`, `30fps`, H.264, AAC `48kHz`, LUFS/true-peak, black/frozen frames, text bounding-box overflow, missing sources, unsupported claims; blocks `<85/100` or critical fails |
| `analytics_tracker.py` *(new helper)* | Performance history & Studio CSV / optional YouTube Analytics API reader | Tracks views, retention, hook/category/duration experiments without fabricating missing metrics |
| `auto_news_engine.py` | Semantic visual renderer, 4 signature identities, safe-zone text layout, dynamic audio mixing, `.srt` export | Replaces random themes/transitions with 4 signature brand identities, bounding-box auto-fit, phrase-level 3–7 word English captions, `sidechaincompress` ducking, `-ar 48000` |
| `generate_bgm.py` | Procedural royalty-free BGM with clean loops & fades | Adds smooth fade-in/fade-out and asset rights documentation |
| `daily_orchestrator.py` | Orchestrates 4 daily categories with `--dry-run`, retries (up to 3x), quality gate, and checkpointed uploads | Integrates `content_brain.py`, `quality_gate.py`, and `upload_state.json` duplicate prevention |
| `youtube_uploader.py` | Resumable upload with retry/backoff, upload ID tracking, and optional `--publish-at` | Exponential backoff on transient HTTP 5xx/429, never swallows errors |
| `.github/workflows/daily_fact_engine.yml` | Cloud workflow with concurrency lock, pip cache, pre-generation support, and artifact retention | Preserves `cron-job.org` `workflow_dispatch`, prevents concurrent push races, uploads MP4s as temporary artifacts in dry-run |

## Verification Plan
1. Run `py_compile` and unit checks across all modules.
2. Execute `python daily_orchestrator.py --dry-run` on branch `v2-editorial-upgrade` to generate 4 sample MP4s + `.srt` files + `quality_reports.json` **without** uploading publicly.
3. Inspect sample frames, `ffprobe` streams, `ebur128` loudness, and quality scores.
4. Generate `architecture.md`, `before_after_comparison.md`, `analytics_strategy.md`, and `test_results.md` for user review before merging to `main`.
