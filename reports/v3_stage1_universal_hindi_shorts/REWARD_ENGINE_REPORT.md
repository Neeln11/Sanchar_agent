# Stage 1 — Reward Engine Report

Implemented in `reward_engine.py` (`REWARD_VERSION = "1.0.0"`):
- **Provisional Shorts Weights (Separate from Cartoon Weights):** `audience_retention` (`0.30`), `viewed_vs_swiped` (`0.20`), `engaged_views_rate` (`0.15`), `avg_watch_duration_norm` (`0.15`), `engagement_lcs` (`0.10`), `subscriber_growth` (`0.10`).
- **Correlation Monitoring:** On synthetic simulation data (`LEARNING_SIMULATION_BENCHMARK.json`), Pearson correlation between retention % and avg watch duration was `r = 0.9978`, confirming why future weight tuning must monitor double-counting.
- **Missing & Delayed Snapshots:** Supports `1h`, `6h`, `24h`, `72h`, `168h` windows; renormalizes strictly over observed metrics (`missing != 0`), records `reward_completeness`, and returns `status="PENDING", computed_reward=None` for unpublished videos.
