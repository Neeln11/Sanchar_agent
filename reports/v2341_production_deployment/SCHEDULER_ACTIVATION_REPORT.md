# Scheduler Activation & Exact `cron-job.org` Configuration

## 1. Mandatory Pre-Activation Actions
1. **Disable** the old `16:45 IST` `cron-job.org` trigger (prevents `full_batch` race/waste against the new dispatcher).
2. **Add GitHub Secret `TFE_ANALYTICS_ENC_KEY`** (random >= 16-char passphrase) in `Settings -> Secrets and variables -> Actions` before running `analytics_collector.yml` with `dry_run=false`.
3. **Create a Fine-Grained GitHub PAT** scoped strictly to `Neeln11/Sanchar_agent` with `Actions: Read and write` permission for `cron-job.org` HTTP `POST` calls.

## 2. Exact `cron-job.org` Job 1 — Autonomous Periodic Dispatcher
- **URL:** `https://api.github.com/repos/Neeln11/Sanchar_agent/actions/workflows/periodic_dispatcher.yml/dispatches`
- **Method:** `POST`
- **Schedule:** Every 15 minutes (`*/15 * * * *`, `Asia/Kolkata`)
- **Headers:**
  - `Authorization: Bearer <GITHUB_PAT>`
  - `Accept: application/vnd.github+json`
  - `Content-Type: application/json`
  - `User-Agent: cron-job.org`
- **Body:** `{"ref":"main","inputs":{"dry_run":false,"live_slots":true}}`

## 3. Exact `cron-job.org` Job 2 — Encrypted Analytics Collector
- **URL:** `https://api.github.com/repos/Neeln11/Sanchar_agent/actions/workflows/analytics_collector.yml/dispatches`
- **Method:** `POST`
- **Schedule:** `30 9,14,19,22,3 * * *` (`Asia/Kolkata` — captures ~1h, ~6h, ~24h, ~72h, ~7d windows)
- **Headers:** Same as Job 1 (`Authorization`, `Accept`, `Content-Type`, `User-Agent`)
- **Body:** `{"ref":"main","inputs":{"dry_run":false,"max_videos":"50"}}`
