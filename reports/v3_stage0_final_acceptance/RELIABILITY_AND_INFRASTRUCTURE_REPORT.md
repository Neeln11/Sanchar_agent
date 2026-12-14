# Reliability, Scheduling & YouTube Policy Report (Stage 0 Tasks 6 & 8)

## 1. Concurrent Reservation & Terminal State Verification (`run_stage0_foundation_tests.py`)
Verified via `test_05` and `test_06` against `schedule_manager.py`:
- Competing runners for the same `(date_compact, slot_id)` are rejected (`Concurrent execution active`).
- Owning runner transitions cleanly from `RUNNING -> FAILED` and `RUNNING -> UPLOADED`.
- `merge_durable_state_snapshots()` preserves existing `UPLOADED` records against stale `RUNNING` snapshots.
- Stale/failed reservations recover cleanly for retries, while `UPLOADED` blocks duplicate uploads (`ALREADY_UPLOADED`).
- Network failure during `sync_and_push_durable_state()` returns `False` fail-closed without corrupting state.

## 2. Dec 10 Stale `RUNNING` Cleanup Procedure (Do Not Mutate `main` Yet)
Reconciliation against `origin/main:Viral_Clips/Metadata/upload_state.json` confirms only `DAILY_20261210_01_INTL_TOP5` (`XPLvtl-45u8`) and `DAILY_20261210_04_FREE_AI_TOOL` (`9ZGuInMyHOs`) were uploaded. `20261210_INDIA_TOP5_1_83cb1b06` and `20261210_INDIA_TOP5_2_4d6fe03b` were blocked by the Quality Gate before upload.
- **Safe Non-Destructive Correction (for owner-approved rollout):** Update only `"status": "FAILED"`, `"detail": "Quality gate blocked pre-V2.3.4.2; reconciled"`, and `"updated_at_utc"` on those two keys in `Viral_Clips/Metadata/slot_execution_state.json` on `main`, preserving `execution_id` and `started_at_utc`.

## 3. Live Scheduler & Fixed-Trigger Proposal
- **Current Live Status (Read-Only):** Verified on `main` that `The Fact Engine Autonomous Dispatcher` fires every ~15 minutes (`04:01Z`–`05:31Z`) and `The Fact Engine Analytics Collector` executes daily (`04:00Z`), all `completed success`.
- **Pilot / Production Fixed-Trigger Proposal:** For future 1-Short/day pilot and 2-Shorts/day production, fixed `cron-job.org` triggers (e.g., `12:30 IST` for `13:00 IST` publish; `17:30 IST` for `18:00 IST` publish) eliminate the ~2,880 monthly empty dispatcher runs while preserving exclusive reservations, idempotency, duplicate prevention, emergency pause, and 30-min generation lead time.

## 4. Corrected Monthly Compute & Storage Estimates
- **Measured Warm Single-Slot Cloud Execution:** `5m47s`–`12m37s` (`~8m 26s` avg; GitHub Actions rounds billable usage up per whole minute per job, i.e., `~9 min` rounded avg).
- **Public Repository (`Neeln11/Sanchar_agent`):** **`$0.00/month`** (unlimited standard Linux runner minutes on public repos).
- **Hypothetical Private Repository (2,000 free min/month limit):**
  - 4 Shorts/day (30d): `~1,011` actual min (`~1,080` rounded) + `~2,880` dispatcher checks × `1` rounded min = `~3,960 min` (would exceed 2,000 min unless using fixed triggers).
  - With **fixed triggers** (2 Shorts/day): `2 × 9 × 30 = 540` rounded min + `~30` analytics min = **`~570 min/month`** (well under 2,000 min).
- **Artifacts/Cache:** 7-day artifact retention (`~15–25 MB`/run) and `< 5 GB` HF model cache stay within GitHub free storage limits.

## 5. YouTube API & Policy Audit
- **API Project Audit & Public Upload Eligibility:** Current YouTube Data API v3 documentation states unverified projects are no longer universally restricted to private-only `videos.insert` within default limits (`100` `videos.insert`/day at `100` units each; compliance audit required for quota extensions). However, this Google Cloud project's historical YouTube API Compliance Audit record cannot be queried via API and remains **UNVERIFIED** in Console (though Dec 10 public uploads `XPLvtl-45u8` and `9ZGuInMyHOs` succeeded).
- **Synthetic Content Disclosure:** Realistic altered/synthetic audio/video requires the YouTube Studio altered/synthetic disclosure flag; non-realistic animation generally does not.
- **Inauthentic Content & Monetization:** Avoid repetitive templated slideshows; maintain original narrative, factual synthesis, and creative value for YPP eligibility.
- **Made for Kids (COPPA):** Future children's animated stories (`moral_180s` / `adv_180s` style) must be accurately designated `Made for Kids`, which disables personalized ads, comments, and notifications.
- **SRT Captions:** `youtube_uploader.py` lacks `https://www.googleapis.com/auth/youtube.force-ssl` (`403 CAPTION_UPLOAD_WARNING`); burned-in captions remain active and credentials were not modified.
