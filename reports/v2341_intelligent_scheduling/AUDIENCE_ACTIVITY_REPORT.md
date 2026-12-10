# Historical Channel Analytics & Audience Activity Report (Phase 1)

**Collected At:** 2026-12-10 (Live YouTube Data API v3 + YouTube Analytics API v2)
**Channel:** `The Fact Engine` (`34` total uploads, `415` cumulative views, `0` subscribers)
**Source Artifact:** [HISTORICAL_CHANNEL_ANALYTICS.json](file:///d:/GTA%206/reports/v2341_intelligent_scheduling/HISTORICAL_CHANNEL_ANALYTICS.json)

## 1. Key Findings
- **Publication Time Clustering:** `26/34` (`76.5%`) of historical uploads were published at `17:xx IST`, `4` at `18:xx IST`, and `4` at `00:xx IST`. **Zero** videos were published at `08:30 IST`, `13:00 IST`, or `21:00 IST`.
- **Top Performing Shorts (by Analytics Views):**
  1. `B7pl0BjLhVc` (`hr=18`, `30s`): `96` views, `12` engaged views, `65.96%` avg percentage viewed, `1` like.
  2. `GjtHWxgbOQE` (`hr=18`, `32s`): `45` views, `5` engaged views, `50.94%` avg percentage viewed.
  3. `i_W3xot6sbY` (`INDIA_TOP5_2`, `hr=17`, `49s`): `35` views, `11` engaged views, `60.91%` avg percentage viewed.
  4. `JOIcFtxZsdQ` (`FREE_AI_TOOL`, `hr=17`, `35s`): `23` views, `0` engaged views.
  5. `2UuZBFM5zTQ` (`hr=17`, `60s`): `22` views, `9` engaged views, `80.22%` avg percentage viewed.
- **Audience Geography:** Predominantly India (`IN`: `275` views, `41` min watched).
- **Traffic Sources:** `SHORTS` (`248` views), `YT_SEARCH` (`70`), `YT_CHANNEL` (`37`), `SUBSCRIBER` (`7`), `YT_OTHER_PAGE` (`3`).

## 2. Explicit Sufficiency & Heatmap Limitation
- **Status:** **`INSUFFICIENT_HISTORICAL_DATA`** for peak-time discovery. Because 76.5% of uploads occurred at 17:xx IST with tiny sample sizes (`n=4` at 18:xx, `n=4` at 00:xx, `n=0` in morning/midday/night windows), no statistically valid peak-hour conclusion can be drawn from historical data.
- **YouTube Studio Heatmap:** The "When your viewers are on YouTube" heatmap is **not** exposed by YouTube Analytics API v2. An optional manual JSON input (`Viral_Clips/Metadata/audience_heatmap_manual.json`) is supported without browser scraping.
- **Hourly Metrics:** Historical 1h/6h snapshots were not collected previously and are not fabricated.
