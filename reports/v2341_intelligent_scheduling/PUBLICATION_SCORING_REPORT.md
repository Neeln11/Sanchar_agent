# Publication Performance Scoring Report (Phase 6)

- **Module:** [publication_scorer.py](file:///d:/GTA%206/publication_scorer.py) (`score_publication_cohort`)
- **Independence:** Completely separate from mandatory Content Quality Gate (`quality_gate.py`). High predicted or observed engagement never overrides factual, acoustic, or copyright gates.

## Weights & Normalization
| Metric | Weight | Safeguard |
|---|---:|---|
| `engaged_views` | 35% | Winsorized `[p05, p95]` normalization |
| `audience_retention` (`avg_percentage_viewed`) | 25% | Winsorized `[p05, p95]` normalization |
| `likes` | 15% | Blended count + rate; dampened (`0.1x`) when `views < 10` |
| `comments` | 10% | Blended count + rate; dampened (`0.1x`) when `views < 10` |
| `subscribers_gained` | 10% | Winsorized normalization |
| `shares` | 5% | Winsorized normalization |

Missing metrics remain `None` and are excluded from the denominator while reporting `score_coverage_pct` and `confidence` (`LOW`, `MEDIUM`, `HIGH`).
