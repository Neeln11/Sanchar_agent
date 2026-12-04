# Analytics & Controlled Experiment Strategy (`analytics_tracker.py`)

## 1. Data Collection (Zero Fabricated Metrics)
- Every published video records its metadata (`video_id`, `category`, `template`, `anim_mode`, `duration_sec`, `hook`, `cta`, `published_utc`) into `Viral_Clips/Metadata/performance_history.json`.
- Real metrics (`Views`, `Engaged views`, `Average view duration`, `Average percentage viewed`, `Likes`, `Comments`, `Subscribers gained`) are populated **only** from:
  1. Manual **YouTube Studio CSV exports** placed at `Viral_Clips/Metadata/studio_export.csv` (`import_studio_csv()`), or
  2. Optional read-only YouTube Analytics API integration when `yt-analytics.readonly` scope is explicitly authorized.
- Stayed-to-watch vs. swiped-away metrics are ingested via Studio CSV export when unavailable from the API.

## 2. Controlled Experimentation Rules
- Change **one variable at a time** (e.g., hook phrasing or target duration `35s` vs `50s`) over a minimum sample size of **12–20 Shorts per variant** before altering production defaults.
- Never optimize exclusively for clicks/views at the expense of factual accuracy, source attribution, or monetization originality compliance.
