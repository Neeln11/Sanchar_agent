# Stage 1.1 — Reward Engine & YouTube Analytics Availability Audit

- **Redundancy Resolution (`reward_engine.py`):** Retained `REWARD_VERSION_V1 = "1.0.0"` for traceability (where `audience_retention` and `avg_watch_duration_norm` correlated `r=0.9978`), and introduced `REWARD_VERSION = "1.1.0"` (`SHORTS_WEIGHTS_V1_1`: `0.35` retention, `0.20` viewed_vs_swiped, `0.15` engaged_views_rate, `0.15` engagement_lcs, `0.15` subscriber_growth), removing redundant `avg_watch_duration_norm` from Shorts scoring while keeping `low_sample_uncertainty` (`1.96 * sqrt(p*(1-p)/n)`).
- **YouTube Analytics API Audit (`analytics_collector.py:181-192`):**
  - **Available:** `views`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `likes`, `comments`, `shares`, `subscribersGained`, `subscribersLost`, and conditionally `engagedViews`.
  - **Unavailable (`UNAVAILABLE`):** `viewed_vs_swiped` is NOT returned by `ya_base` in standard YouTube Analytics v2 API and is explicitly marked unavailable in `YOUTUBE_ANALYTICS_API_AVAILABILITY` (never fabricated; missing metrics are never treated as zero).
- **Invariants:** Unpublished videos stay `status="PENDING", computed_reward=None`; duplicate episode updates are rejected via `rewarded_episodes`.
