# The Fact Engine V2 — System Architecture

## 1. End-to-End Pipeline Flow
```
cron-job.org (5:00 PM IST / 11:30 UTC)
   └─▶ GitHub Actions (.github/workflows/daily_fact_engine.yml, concurrency-protected)
         ├─▶ generate_bgm.py (procedural WAV tracks with fade-in/out)
         ├─▶ youtube_uploader.py --check (OAuth token refresh check)
         └─▶ daily_orchestrator.py
               ├─▶ content_brain.py (7-factor editorial scoring, <24h freshness, cross-check, AI tool verification)
               ├─▶ auto_news_engine.py + pronunciation.py (4 signature themes, semantic scenes, Hindi TTS, SRT export, sidechain ducking)
               ├─▶ quality_gate.py (100-pt rubric, threshold 85/100, up to 3x retry, hard-block on critical fails)
               ├─▶ youtube_uploader.py (resumable upload + exponential backoff + upload_state.json dedupe)
               └─▶ analytics_tracker.py (records published metadata & ingests Studio CSV / optional Analytics API)
```

## 2. Four Signature Brand Identities
| Category | Theme Key | Palette | Transition | Mascot |
|---|---|---|---|---|
| International News | `SIG_INTL_NAVY` | Navy `#071024` + Electric Blue `#38BDF8` | `SLIDE_LEFT` | Off |
| India National News | `SIG_INDIA_SAFFRON` | Charcoal `#121216` + Saffron `#F97316` | `CROSSFADE` | Off |
| Business & Tech | `SIG_BIZ_EMERALD` | Matte Black `#0A0F0D` + Emerald `#10B981` | `ZOOM_IN` | Off |
| Free AI Tool | `SIG_AI_INDIGO` | Deep Indigo `#0B0718` + Lavender `#8B7BFF` | `CROSSFADE` | Optional On |

## 3. Required GitHub Secrets & Optional API Keys
- `CLIENT_SECRETS_JSON` *(required)* — Google Cloud OAuth Desktop client JSON
- `YOUTUBE_TOKEN_JSON` *(required)* — Authorized YouTube Data API v3 refresh token JSON
- `META_CONFIG_JSON` *(optional)* — Facebook/Instagram Graph API credentials
- `GEMINI_API_KEY` / `GROQ_API_KEY` *(optional)* — Free-tier LLM script polish (pipeline runs deterministically if omitted)
