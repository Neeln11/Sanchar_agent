# Persistence & Concurrency Validation — V2.3.1

- **Durable Files Persisted Back to GitHub Repo (Non-Dry-Run Only):**
  - `Viral_Clips/Metadata/upload_state.json` (saved per-slot inside loop via `persist_durable_state()` AND in workflow final step `if: ${{ always() && !inputs.dry_run }}`)
  - `Viral_Clips/Metadata/used_headlines.json`
  - `Viral_Clips/Metadata/content_history.json` (7-day news / 30-day AI tool cooldown)
  - `Viral_Clips/Metadata/performance_history.json`
  - `quality_reports.json`, `claim_verification.json`, `acoustic_validation.json`
- **Dry-Run Isolation Verified:** In run `47628938605`, `Verify YouTube auth` and `Save ... back to repo` were both `skipped`, and zero public uploads or state mutations occurred.
- **Concurrency & Crash Recovery:** Workflow uses `concurrency.group: fact-engine-daily-pipeline` (`cancel-in-progress: false`); `youtube_uploader.py --reconcile-id` prevents duplicate public videos if runner terminates after YouTube accepts an upload.
- **YouTube Advanced Features Note:** Video verification & advanced features are enabled on the channel, which unlocks longer uploads/API scaling, but does **not** make Shorts description URLs clickable or guarantee monetization/views.
