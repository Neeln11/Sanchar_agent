# Stage 1 — Runtime & Cost Report

- **API & Cloud Expenditure:** `$0.00` (zero paid APIs, zero billing activation, free-tier / open-weights `IndicF5` + `IndicConformer` + `LinUCB` pure NumPy).
- **Local 6-Episode Pilot Runtime (Windows CPU `TFE_FORCE_CPU=1`):**
  - `s1_01_space`: `270.44s`
  - `s1_02_nature`: `297.72s`
  - `s1_03_science`: `236.73s`
  - `s1_04_psychology`: `211.80s`
  - `s1_05_perception`: `234.04s`
  - `s1_06_mystery`: `300.16s`
  - Average per Short locally: `~258.5s` (`~4.3 min`).
- **Cloud GitHub Actions Quota:** Measured in `CLOUD_VALIDATION_REPORT.md` from Run `49600534380` (`2` Shorts per day target fits well within standard public-repo / free-tier budgets).
