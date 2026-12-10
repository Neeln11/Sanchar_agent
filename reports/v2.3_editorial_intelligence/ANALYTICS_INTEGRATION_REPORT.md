# Analytics Integration Report — V2.3 (`analytics_tracker.py`)

## 1. YouTube Analytics API v2 Status
- **Status:** **`AVAILABLE`** (enabled on Google Cloud Project `864140688004`!).
- **Live Verification (`python analytics_tracker.py --fetch-api`):** Successfully returned real historical metrics (`views`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `likes`, `comments`, `shares`, `subscribersGained`) for Dec 1–3 videos (`B7pl0BjLhVc`: `70` views, `20s` AVD, `66.98%` APV; `GjtHWxgbOQE`: `42` views; `mV42IctvxCc`: `15` views; `2-qA9e34C6Q`: `12` views).
- **Dec 5 Videos (`m_05DOGgB2A`, `uSGK5CVWlPI`, `JOIcFtxZsdQ`, `i_W3xot6sbY`):** Analytics API lags 24–48h after upload (`INSUFFICIENT_DATA` in Analytics API; Data API v3 `videos().list` shows `0, 0, 0, 1` views at 17:23 IST).

## 2. Supported Statuses & Studio CSV Fallback
- Explicit statuses: `AVAILABLE`, `PENDING`, `API_DISABLED`, `AUTH_REQUIRED`, `NOT_SUPPORTED`, `INSUFFICIENT_DATA`.
- Shorts-specific metrics not returned by Analytics API v2 (`Stayed to watch %`, `Swiped away %`) are ingested cleanly via YouTube Studio CSV (`python analytics_tracker.py --import-csv`) without fabrication.
- 14-day baseline gate (`strategy_readiness_status(min_days=14)`) blocks automated strategy changes until `>= 14` days of data exist.
