# Automatic Analytics Collection Report (Phase 5)

- **Module:** [analytics_collector.py](file:///d:/GTA%206/analytics_collector.py)
- **Workflow:** [.github/workflows/analytics_collector.yml](file:///d:/GTA%206/.github/workflows/analytics_collector.yml) (`workflow_dispatch`, read-only `--dry-run` supported)
- **APIs Used:** YouTube Data API v3 (public counters + upload discovery) & YouTube Analytics API v2 (`yt-analytics.readonly`: `views`, `engagedViews`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `likes`, `comments`, `shares`, `subscribersGained`, `subscribersLost`).

## Live Dry-Run Verification
Executed `python analytics_collector.py --dry-run --max-videos 50`:
- `status`: `OK`
- `engaged_views_supported`: `true`
- `videos_inspected`: `34`
- `analytics_rows_found`: `21`
- `dry_run`: `true` (zero state mutations)

## Data Integrity Guarantees
- Records exact `observed_at_utc`, `video_age_hours`, and `window` (`1h`, `6h`, `24h`, `72h`, `7d`, or `mature_archive`).
- Never backfills missed 1h/6h windows or fabricates missing metrics (`None` preserved).
- Handles API 401/403/429 errors, deleted/private videos (`DELETED_OR_INACCESSIBLE`), and 30-minute response caching deterministically without LLM calls.
