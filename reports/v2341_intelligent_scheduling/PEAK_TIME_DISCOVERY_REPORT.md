# Statistical Peak-Time Discovery Report (Phase 7)

- **Module:** [publication_scorer.py](file:///d:/GTA%206/publication_scorer.py) (`discover_peak_times`)
- **Minimum Evidence Threshold:** `>= 10` non-confounded comparable observations across `>= 2` candidate windows (`min_lift_points >= 5.0` and `lift > 1.5 * combined_SE`).

## Real Channel Result (`34` Historical Videos)
- **Classification:** **`INSUFFICIENT_EVIDENCE`** (`safe_to_adapt_schedule: false`)
- **Reason:** `Need >= 10 non-confounded observations in >= 2 candidate windows; found 1 mature windows.` (`17:00 IST` has `n=26`; `18:00 IST` has `n=4`; `00:00 IST` has `n=4` and is category-confounded `UNKNOWN`; `08:30`, `13:00`, `21:00` IST have `n=0`).
- **Evidence Distinction:** Explicitly separates `VERIFIED_AUDIENCE_ACTIVITY` (manual studio heatmap), `OBSERVED_HISTORICAL_PERFORMANCE`, `EXPERIMENTAL_RECOMMENDATION`, and `INSUFFICIENT_EVIDENCE`.
