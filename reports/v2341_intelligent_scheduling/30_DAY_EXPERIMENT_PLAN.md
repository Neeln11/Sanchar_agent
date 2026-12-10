# Controlled 30-Day Learning Strategy (Phase 8)

Implemented via `get_experiment_phase()` in [publication_scorer.py](file:///d:/GTA%206/publication_scorer.py) and `apply_schedule_update()` / `rollback_schedule()` in [schedule_manager.py](file:///d:/GTA%206/schedule_manager.py):

1. **Days 1–7 (`DAYS_1_7_BASELINE`):** Fixed provisional windows (`08:30`, `13:00`, `18:00`, `21:00` IST) to establish baseline equivalent-age metrics.
2. **Days 8–14 (`DAYS_8_14_CONTROLLED_EXPLORATION`):** Balanced category rotation across suitable windows so category popularity is not confounded with time-of-day.
3. **Days 15–30 (`DAYS_15_30_EVALUATION`):** Equivalent-age statistical comparison across windows, weekdays vs weekends, and categories.
4. **Day 31+ (`DAY_31_PLUS_ADAPTIVE`):** Weekly schedule recommendations applied ONLY when `min_samples_per_window >= 10` across `>= 2` non-confounded windows, `lift >= 5.0` pts (`> 1.5 * combined_SE`), `min_spacing_minutes >= 180`, and no already-scheduled uploads are affected. Otherwise retains current schedule.
