# The Fact Engine V2.2 — Cloud Validation, Deployment & Rollback Plan

## 1. GitHub Actions Validation (`.github/workflows/daily_fact_engine.yml`)
- **`workflow_dispatch` `dry_run` boolean input:** Verified (`type: boolean`, `default: false`).
- **Dry-run upload guard:** When `dry_run == true`, `Verify YouTube auth` is skipped, `daily_orchestrator.py --dry-run` skips `youtube_uploader.py`, and `Save used_headlines.json & upload_state.json back to repo` is skipped.
- **Ubuntu dependencies & Linux fonts:** Installs `ffmpeg`, `fonts-dejavu-core`, `fonts-liberation`, and `requirements.txt` (`edge-tts`, `opencv-python-headless`, `pillow`, `numpy`, `google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2`, `requests`). Both `auto_news_engine.py` and `quality_gate.py` fall back to `/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf` and `LiberationSans-Bold.ttf` and `"ffmpeg"` on Linux.
- **Workflow artifacts (`actions/upload-artifact@v4`, 7-day retention):** Saves `quality_reports.json`, `claim_verification.json`, `Viral_Clips/Metadata/daily_run.log`, `Viral_Clips/Metadata/v2_episode_*.json`, `*.srt`, and `*.mp4`.
- **Cloud Run Status:** **Not executed from this machine** (`gh` CLI is not installed locally).

### Manual Cloud Dry-Run Instructions
1. Open `https://github.com/Neeln11/Sanchar_agent/actions/workflows/daily_fact_engine.yml`.
2. Click **Run workflow**.
3. Select branch **`v2-editorial-upgrade`**.
4. Check **`dry_run`** (`true`) and leave `publish_offset_hours` at `0`.
5. Click **Run workflow** and download the `fact-engine-v2-outputs` artifact after completion.

---

## 2. Benchmark & Monthly Projection (Measured Local vs. Estimated Cloud)
### Measured Local Execution (`daily_orchestrator.py --dry-run`)
- **Total End-to-End Duration:** `3m 33s` (`213s`)
  - RSS retrieval & verification + planning: `30s`
  - Slot 1 (`INTL_TOP5`, `66.57s`): `47s` (`2,796,917` bytes MP4, `1,728` bytes SRT)
  - Slot 2 (`INDIA_TOP5_1`, `65.13s`): `55s` (`2,559,183` bytes MP4, `1,473` bytes SRT)
  - Slot 3 (`INDIA_TOP5_2`, `77.07s`): `52s` (`3,355,940` bytes MP4, `1,769` bytes SRT)
  - Slot 4 (`FREE_AI_TOOL`, `34.40s`): `29s` (`1,849,993` bytes MP4, `676` bytes SRT)
- **Measured Daily Artifact Size (4 MP4 + 4 SRT):** `10.08 MB/day` (`~70.6 MB` rolling over 7-day retention).

### Estimated GitHub Actions (`ubuntu-latest`) Monthly Usage (4 videos/day = 120 videos/30-day month)
- **Dependency install (pip cached + apt):** *Estimated* `~45–90s/run`
- **Render + TTS + Quality Gate + Upload:** *Estimated* `~4–8 min/run` (2-vCPU GitHub-hosted runner)
- **Total monthly runner minutes:** *Estimated* `~180–270 min/month` (Free tier on public repo: unlimited; private repo free tier: `2,000 min/month`)
- **Estimated Monthly Infrastructure Cost:** **\$0/month** (GitHub Actions free tier + `edge-tts` free + RSS free + YouTube Data API v3 free quota `10,000 units/day`, `4 uploads × 1,600 = 6,400 units/day`; optional `GEMINI_API_KEY` / `GROQ_API_KEY` free tiers).

---

## 3. Production Safety & Recovery Verification (5/5 Passed)
- **Concurrency:** `concurrency.group: fact-engine-daily-pipeline` with `cancel-in-progress: false`.
- **Dry-run isolation:** Verified `dry_run=True` does not modify `used_headlines.json`, `upload_state.json`, or call `youtube_uploader.py`.
- **Partial failure / interrupted recovery:** `daily_orchestrator.py` now persists `upload_state.json` and `used_headlines.json` immediately after each successful slot upload inside the loop, so re-running after a partial failure skips already-uploaded slots.
- **OAuth & API retries:** `youtube_uploader.py` refreshes expired tokens (`creds.refresh(Request())`), retries chunked uploads 3× with exponential backoff (`2s, 4s`), and never logs secret contents.
- **Git push conflict handling:** Workflow pulls `--rebase origin "${{ github.ref_name }}"` with fallback merge `-X ours`.
- **Critical `NOT_EVALUATED` / missing media:** Missing or unprobed MP4/SRT fails `evaluate_video_quality()` (`passed=False`), blocking upload.

---

## 4. Scheduling Verification (5:00 PM IST Target)
- **Current state:** `.github/workflows/daily_fact_engine.yml` has `workflow_dispatch` only (no active `schedule:` cron; external `cron-job.org` triggers it).
- **Finding:** Triggering at `5:00 PM IST` means videos finish rendering & uploading at `~5:05–5:10 PM IST`.
- **Recommended pre-generation configuration (pending your approval):**
  - Trigger generation at **4:45 PM IST** (`11:15 UTC`) with `publish_offset_hours = 0.25` (`--publish-offset-hours 0.25`), which sets YouTube `privacyStatus: "private"` + `publishAt` ~15 minutes ahead so all 4 Shorts go live at **5:00 PM IST**.
  - Active schedule was **NOT** modified.

---

## 5. Final Video & Analytics Readiness
- **Video Inspection:** Visually verified all 4 contact sheets (`contact_sheet_1..4.jpg`), 4 `.srt` files, and `claim_verification.json` (`0` black frames, `0` frozen frames, `0` caption overflows/overlaps, `94–98/100` Quality Gate scores).
- **Known Limitations:**
  - `GEMINI_API_KEY` / `GROQ_API_KEY` are not configured locally, so `semantic_content_hook.llm_review` reports `NOT_EVALUATED` (deterministic checks are active). Add either key to GitHub Secrets to enable live LLM editorial polish.
  - Cloud GitHub Actions execution has not yet been triggered from GitHub UI.
- **Analytics (`analytics_tracker.py`):** Tracks `video_id`, `category`, `template`, `anim_mode`, `duration_sec`, `hook_type`, `hook`, `cta`, `published_utc`, imports YouTube Studio CSV exports (`views`, `engaged_views`, `avg_view_duration`, `avg_percentage_viewed`, `likes`, `comments`, `subscribers_gained`), and enforces `>= 14` days of data via `strategy_readiness_status(min_days=14)`.

---

## 6. Deployment & Rollback Commands
- **Rollback Commit on `main`:** `91da438ffecd607984727f63247073c6fe48451e`
- **Deploy (only after your approval & passing cloud dry-run):**
  ```bash
  git checkout main
  git merge --no-ff v2-editorial-upgrade
  git push origin main
  ```
- **Rollback `main` if needed:**
  ```bash
  git checkout main
  git reset --hard 91da438ffecd607984727f63247073c6fe48451e
  git push --force-with-lease origin main
  ```
