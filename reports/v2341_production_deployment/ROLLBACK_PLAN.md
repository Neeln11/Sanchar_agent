# Production Rollback & Emergency Pause Plan (Phase 12)

- **Instant Emergency Pause (No Code Change):** Set `"paused": true` in `publication_schedule.json` on `main` — both `daily_orchestrator.py` and `dispatcher.py` halt immediately without uploading.
- **Schedule Rollback:** `python -c "import schedule_manager as sm; sm.rollback_schedule()"` restores prior validated schedule version.
- **Git Backup Tag:** `backup-main-pre-v2341-be618de` (preserves pre-V2.3.4.1 `main`, noting we must NEVER roll back to pre-V2.3.4 Edge-TTS code).
- **No Auto-Delete:** Never delete or modify already-uploaded/scheduled YouTube videos without explicit owner approval.
