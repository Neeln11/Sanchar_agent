# Deployment & Scheduler Recommendation (V2.3.4.2)

## 1. Current Safety State
- **Production branch (`main`):** Untouched at `494e646bb90247c784f06a46532d07cb226a2459` (remote) / `cb02a94` (pre-sync local).
- **Development branch (`v2.3-editorial-intelligence`):** Holds verified V2.3.4.2 commit (`1fee70754fcaebe1218c07a016bb1f666f337370` + reports).
- **Live Scheduler (`cron-job.org`):** Untouched.
- **YouTube Channel (`@thefact-engine`):** Zero videos uploaded, modified, or deleted during V2.3.4.2.

## 2. Recommended Owner Review & Controlled Rollout
1. **Manual Owner Review:** Listen to the 8 generated MP4s in `reports/v2342_production_quality/local_batch_1/` and `local_batch_2/` (remember `AUDIO_PLAYBACK_BY_HUMAN_NOT_PERFORMED` applies to automated runs) to confirm Hindi voice naturalness, BGM balance, and visual polish.
2. **Stale Reservation Cleanup:** Clear the two historical `RUNNING` entries from Dec 10 (`20261210_INDIA_TOP5_1`, `20261210_INDIA_TOP5_2`) in `upload_state.json` on `main` when merging.
3. **Merge Only After Approval:** Fast-forward/merge `v2.3-editorial-intelligence` into `main` only after explicit owner sign-off, keeping the existing 4-slot experimental schedule (`08:30`, `13:00`, `18:00`, `21:00` IST with 30-minute generation lead times).
4. **Optional Future Polish (Non-Blocking):** Normalize Unicode U+2011 (`‑`) to ASCII `-` before frame rendering, and (if SRT track uploads are desired) reauthorize `youtube_token.json` with `youtube.force-ssl` per `YOUTUBE_CAPTION_PERMISSION_REPORT.md`.
