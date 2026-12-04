# Cloud & Local Performance Benchmark (V2.2)

## Measured GitHub Actions Cloud Dry-Run (`ubuntu-latest`)
- **Run URL:** https://github.com/Neeln11/Sanchar_agent/actions/runs/47353933328
- **Branch / Commit:** `v2-editorial-upgrade` (`3545b5eac2cc98eb0c214119d827eaddf417eac2`)
- **Conclusion:** **`success`** (all 4 slots passed Quality Gate; `--dry-run` exits `1` if any slot fails)
- **Total Workflow Duration:** **`3m 33s`** (`14:26:19Z` – `14:29:52Z`)
  - Setup + Checkout + Python 3.11 cache: `17s`
  - `Install system dependencies (FFmpeg + Fonts)`: **`28s`**
  - `Install Python dependencies` (pip cached): **`8s`**
  - `Generate royalty-free BGM tracks`: **`1s`**
  - `Verify YouTube auth`: **`skipped`** (safe dry-run)
  - `Run V2 Fact Engine Orchestrator & Quality Gate` (RSS + verification + Hindi TTS + rendering + Quality Gate for 4 videos): **`2m 35s` (`155s`)**
  - `Upload Quality Reports & Rendered Artifacts`: **`2s`**
  - `Save used_headlines.json & upload_state.json back to repo`: **`skipped`** (zero state mutations)
- **Measured Artifact (`fact-engine-v2-outputs`):** **`9,686,162` bytes (`9.24 MB`)**

## Projected Monthly Usage (4 videos/day, 120 videos/30-day month)
- **GitHub Actions Runner Minutes:** `~3.55 min/day × 30 = ~106.5 min/month` (vs `2,000 min/month` private free tier / unlimited public repo).
- **Rolling Artifact Storage (7-day retention):** `~9.24 MB/day × 7 = ~64.7 MB` (vs `500 MB` free tier).
- **YouTube Data API v3 Quota:** `4 uploads × 1,600 units + 4 reconciliations × 2 units = 6,408 units/day` (vs `10,000 units/day` free quota).
- **Estimated Monthly Infrastructure Cost:** **\$0/month**.
- **Pre-Generation Schedule Margin:** Starting at **4:45 PM IST (`11:15 UTC`)** completes rendering around **4:49 PM IST**, leaving **~11 minutes** buffer before the absolute **5:00 PM IST (`11:30 UTC`)** `publishAt` target.

## Measured Local Dry-Run Reference
- **Local Windows Duration:** `3m 33s` (`213s`) for all 4 slots (`30s` planning + `47s` + `55s` + `52s` + `29s`), `10.08 MB` uncompressed MP4+SRT output.
