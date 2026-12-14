# Runtime & Cost Report (V2.3.4.2)

## 1. Measured Cloud Runtime (Warm Cache, GitHub Actions `ubuntu-latest`)
- `INTL_TOP5` (`49215120244`): **7m 31s**
- `INDIA_TOP5_1` (`49215127016`): **7m 47s**
- `INDIA_TOP5_2` (`49215133546`): **12m 37s**
- `FREE_AI_TOOL` (`49215140174`): **5m 47s**
- **Total Daily 4-Slot Compute:** **33m 42s / day** (`~8m 26s` average per slot).

## 2. Monthly Projection & Zero-Cost Feasibility
- **Repository Visibility:** `Neeln11/Sanchar_agent` is a **public** GitHub repository, where standard GitHub-hosted Linux runners have **zero billable minute charges** (`$0.00/month`).
- Even under private-repo accounting (2,000 free min/month):
  - 30 days × 33.7 min/day = **1,011 min/month** for 4 Shorts/day.
  - Periodic dispatcher checks (`15-min` cadence, `~20s` each when no slot is due) + daily analytics collector remain well within free-tier compute, with **zero paid APIs, zero billing enabled, and zero payment cards required**.
- **Generation Lead Time:** Observed single-slot durations (`5m47s`–`12m37s`) fit comfortably within the 30-minute generation lead window before scheduled YouTube publication.
