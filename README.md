# The Fact Engine (`Sanchar_agent`)

Autonomous **24/7 Hindi + English YouTube Shorts & Reels** pipeline powered by Python, Pillow, OpenCV, Edge-TTS, FFmpeg, GitHub Actions, and `cron-job.org`.

---

## Daily Schedule (5:00 PM IST Sharp)
Triggered automatically every day at **`11:30 UTC` (`5:00 PM IST`)** via `cron-job.org` → GitHub Actions `workflow_dispatch` (`.github/workflows/daily_fact_engine.yml`), generating and uploading **4 videos/day**:

1. **Top 5 International News (`INTL_TOP5`):** 5 fresh global stories (BBC World, ScienceDaily, Ars Technica, World News) in one Hindi+English Reel.
2. **Top 5 India National News #1 (`INDIA_TOP5_1`):** 5 fresh India national stories (Times of India, The Hindu National, Google News India).
3. **Top 5 India Business & Tech News #2 (`INDIA_TOP5_2`):** 5 fresh India business, economy & AI stories (Economic Times, India Tech/AI, Wired AI).
4. **Live Free AI Tool (`FREE_AI_TOOL`):** Discovers new free/open-source AI tools daily from Product Hunt, Hacker News (`Show HN`), and Google News AI launches (with curated fallback catalog), rendered in `DEEP_INDIGO` / `UNMACHINE_GOLD` UI mockup style.

---

## Key Features
- **Smart Content Brain (`daily_orchestrator.py`):** Scores fresh RSS candidates, prevents mid-word sentence cuts (`smart_trim_sentence`), translates into natural conversational Hindi, and saves `Viral_Clips/Metadata/used_headlines.json` back to the repo so topics and AI tools never repeat.
- **Word-by-Word Kinetic Captions (`auto_news_engine.py`):** Dim-to-bright synchronized word-by-word captions (`DEEP_INDIGO` & `UNMACHINE_GOLD` inspired).
- **40 Animated Charts & Scenes (20 + 20):**
  - *20 Charts:* `VERTICAL_BARS`, `BAR_CHART`, `LINE_CURVE`, `AREA_CHART`, `MULTI_LINE`, `SCATTER_PLOT`, `FUNNEL_CHART`, `PIE_SPLIT`, `STACKED_BAR`, `RADIAL_GAUGE`, `DONUT_STAT`, `RANKING_LEADERBOARD`, `COUNTER_FLIP`, `RADAR_WEB`, `BUBBLE_COMPARE`, `WATERFALL_CHART`, `CANDLE_TREND`, `STEP_LINE_CHART`, `LOLLIPOP_CHART`, `RING_GAUGES_3`
  - *20 Editorial & UI Scenes:* `SPEC_TABLE`, `GRID_2X2`, `STEP_CARDS`, `TIMELINE`, `MILESTONE_ROADMAP`, `STAT_TRIO`, `PROS_CONS`, `QUOTE_CARD`, `CHECKLIST_ANIM`, `COMPARISON`, `WAVEFORM_STAT`, `HEADLINE_CARD`, `ALERT_BREAKING`, `NUMBER_SPOTLIGHT`, `VERSUS_BADGE`, `KEY_WORD_HIGHLIGHT`, `THREE_PILLARS`, `FLOW_ARROWS`, `FAQ_QA`, `CTA_SUMMARY`, plus `UI_APP_WINDOW` & `UI_SPLIT_CARDS`
- **20 Scene-to-Scene Transitions (`ANIM_MODES`):** `SLIDE_LEFT`, `SLIDE_RIGHT`, `SLIDE_UP`, `SLIDE_DOWN`, `DROP_BOUNCE`, `ZOOM_IN`, `ZOOM_OUT`, `SPLIT_WIPE`, `IRIS_CIRCLE`, `PULSE_FLASH`, `CROSSFADE`, `WIPE_LEFT`, `WIPE_RIGHT`, `WIPE_DOWN`, `WIPE_UP`, `DIAGONAL_WIPE`, `BLINDS_HORIZ`, `BLINDS_VERT`, `ROTATE_ZOOM`, `CARD_FLIP`
- **25 Animated Visual Themes + 5 Flow Styles + Mascot:** Includes `DEEP_INDIGO`, `UNMACHINE_GOLD`, and 23 animated dark/neon/editorial backgrounds, 5 continuous progress overlays (`TOP_BAR`, `DUAL_BEAM`, `CORNER_RIBBON`, `PULSE_BORDER`, `DOT_TRACKER`), Date Badge, `@thefact-engine` watermark, and 3-expression animated **EngineCore** mascot.
- **100% Copyright-Safe Audio:** Natural-paced Hindi voiceover (`hi-IN-SwaraNeural` with `0.38s` sentence pauses & phonetic cleanup) + procedural royalty-free BGM (`generate_bgm.py`).

---

## Repository Structure
- `daily_orchestrator.py` — Smart Content Brain, RSS/AI discovery, and 4-video daily pipeline
- `auto_news_engine.py` — 1080×1920 30fps procedural animation, kinetic captions & FFmpeg renderer
- `generate_bgm.py` — Procedural royalty-free WAV background music generator
- `youtube_uploader.py` — YouTube Data API v3 OAuth uploader
- `meta_uploader.py` — Meta Graph API v21.0 uploader for Facebook & Instagram Reels
- `.github/workflows/daily_fact_engine.yml` — Cloud workflow triggered via `workflow_dispatch`

---

## GitHub Secrets Setup
Add these secrets in **Settings → Secrets and variables → Actions**:
- `CLIENT_SECRETS_JSON` — Google Cloud OAuth Desktop client JSON
- `YOUTUBE_TOKEN_JSON` — Authorized YouTube OAuth refresh token JSON
- `META_CONFIG_JSON` *(optional)* — Facebook/Instagram Graph API credentials
