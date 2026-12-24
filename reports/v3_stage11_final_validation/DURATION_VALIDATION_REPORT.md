# Stage 1.1 — Duration Validation Report (30–60s Target)

- **Empirical Calibration:** Measured across the 6 Stage 1 IndicF5 runs: `3.186 words/sec` (`14.987 chars/sec`).
- **Pre-TTS Estimator (`hindi_language_gate.estimate_hindi_narration_duration()`):** Enforces `113–150` Hindi words (~`35–48s`) before synthesis without silence padding or unnatural speed changes.
- **Post-Render Gate (`validate_duration_30_60s()`):** Blocks `< 30.0s` or `> 60.0s` MP4s.
- **Measured Results on Regenerated 6 Episodes (`1080×1920` MP4s):**
  - `s1_01_space_v2`: `43.53s` (est `40.18s`)
  - `s1_02_nature_v2`: `39.36s` (est `35.47s`)
  - `s1_03_science_v2`: `39.47s` (est `37.04s`)
  - `s1_04_psychology_v2`: `41.09s` (est `36.72s`)
  - `s1_05_perception_v2`: `40.80s` (est `39.86s`)
  - `s1_06_mystery_v2`: `38.54s` (est `35.47s`)
