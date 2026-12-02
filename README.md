# The Fact Engine (`Sanchar_agent`)

Autonomous **24/7 Hindi + English YouTube Shorts & Reels** pipeline powered by Python, Pillow, OpenCV, Edge-TTS, FFmpeg, and GitHub Actions.

---

## Daily Schedule (5:00 PM IST)
Runs automatically every day at **`11:30 UTC` (`5:00 PM IST`)** via `.github/workflows/daily_fact_engine.yml` (and can also be triggered manually via **Actions → Run workflow**), generating and uploading **3 videos/day**:

1. **News #1:** High-impact World, X (Twitter) Trending, or Science story with full 5-scene breakdown.
2. **News #2:** High-impact AI & Tech, X AI Buzz, Economy, or Computer Science story.
3. **Free AI Tool:** Daily spotlight on a free AI tool in the market (`UNMACHINE_GOLD` editorial style with step-by-step usage & cost comparison).

---

## Key Features
- **Smart Content Brain (`daily_orchestrator.py`):** Scores fresh RSS candidates (BBC, Wired AI, ScienceDaily, Ars Technica, and X/Twitter index feeds), scrapes full article paragraphs, translates key insights into natural Hindi, and tracks `Viral_Clips/Metadata/used_headlines.json` so topics never repeat.
- **25 Animated Charts & Scenes (`auto_news_engine.py`):**
  - *Charts & Data:* `VERTICAL_BARS`, `BAR_CHART`, `LINE_CURVE`, `AREA_CHART`, `MULTI_LINE`, `SCATTER_PLOT`, `FUNNEL_CHART`, `PIE_SPLIT`, `STACKED_BAR`, `RADIAL_GAUGE`, `DONUT_STAT`, `RANKING_LEADERBOARD`, `COUNTER_FLIP`
  - *Editorial & Breakdown:* `SPEC_TABLE`, `GRID_2X2`, `STEP_CARDS`, `TIMELINE`, `MILESTONE_ROADMAP`, `STAT_TRIO`, `PROS_CONS`, `QUOTE_CARD`, `CHECKLIST_ANIM`, `COMPARISON`, `WAVEFORM_STAT`, `HEADLINE_CARD`
- **10 Transition Animation Modes:** `SLIDE_LEFT`, `SLIDE_RIGHT`, `SLIDE_UP`, `SLIDE_DOWN`, `ZOOM_IN`, `ZOOM_OUT`, `SPLIT_WIPE`, `DROP_BOUNCE`, `IRIS_CIRCLE`, `PULSE_FLASH`
- **16 Visual Themes + Mascot:** Includes `UNMACHINE_GOLD` plus 15 animated dark/neon/editorial themes, Date Badge, `@thefact-engine` watermark, and animated **EngineCore** mascot.
- **100% Copyright-Safe Audio:** Natural-paced Hindi voiceover (`hi-IN-SwaraNeural` with automatic fallback), synced English ASS subtitles, and procedural royalty-free BGM (`generate_bgm.py`).

---

## Repository Structure
- `daily_orchestrator.py` — Smart Content Brain, RSS/X fetcher, and 3-video daily pipeline
- `auto_news_engine.py` — 1080×1920 30fps procedural animation & FFmpeg video renderer
- `generate_bgm.py` — Procedural royalty-free WAV background music generator
- `youtube_uploader.py` — YouTube Data API v3 OAuth uploader
- `meta_uploader.py` — Meta Graph API v21.0 uploader for Facebook & Instagram Reels
- `.github/workflows/daily_fact_engine.yml` — Daily GitHub Actions cloud workflow

---

## GitHub Secrets Setup
Add these secrets in **Settings → Secrets and variables → Actions**:
- `CLIENT_SECRETS_JSON` — Google Cloud OAuth Desktop client JSON
- `YOUTUBE_TOKEN_JSON` — Authorized YouTube OAuth refresh token JSON
- `META_CONFIG_JSON` *(optional)* — Facebook/Instagram Graph API credentials
