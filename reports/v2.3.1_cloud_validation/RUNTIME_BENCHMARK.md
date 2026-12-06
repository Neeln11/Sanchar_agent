# Runtime Benchmark — Cloud Run `47628938605` (`ubuntu-latest`)

- **Total Cloud Workflow Duration:** **`2m 57s`** (`177s`)
  - Job setup + Checkout + Python 3.11 cache: `7s`
  - `Install system dependencies (FFmpeg + Fonts)`: **`14s`**
  - `Install Python dependencies` (cached, incl. `faster-whisper`): **`11s`**
  - `Generate royalty-free BGM tracks`: **`1s`**
  - `Run V2 Fact Engine Orchestrator & Quality Gate` (RSS + verification + TTS + rendering + `faster-whisper` + Quality Gate for 4 Shorts): **`2m 18s` (`138s`)**
  - `Upload Quality Reports & Rendered Artifacts` (`6.69 MB`): **`1s`**
- **Estimated Production Upload Overhead (4 Shorts + `.srt` captions):** `~30–45s`
- **Schedule Margin Analysis (Phase 6):**
  - Existing trigger: **16:45 IST (`11:15 UTC`)** -> Target publish: **17:00 IST (`11:30 UTC`)** (**15-minute window**).
  - Measured total runtime (`~3.5 min` incl. upload) leaves **~11.5 minutes** of headroom even with 1–2 Quality Gate retries! **16:45 IST is sufficient** (no change to `cron-job.org` needed).
