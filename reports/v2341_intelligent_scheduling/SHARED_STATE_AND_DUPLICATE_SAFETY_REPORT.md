# Shared State & Duplicate Prevention Report (Phase 4)

- **Atomic Writes:** `atomic_write_json()` in [schedule_manager.py](file:///d:/GTA%206/schedule_manager.py) writes via `tempfile.mkstemp` + `os.replace`.
- **Slot Reservation & Idempotency:** `acquire_slot_reservation()` records `{date_compact}_{slot_id}` with unique `execution_id`, preventing concurrent duplicate runs (`status == RUNNING` within 45m) and permanent duplicate uploads (`status in (UPLOADED, SKIPPED_MISSED_WINDOW)`).
- **GitHub Actions Concurrency:** `concurrency: group: fact-engine-${{ inputs.execution_mode }}-${{ inputs.slot_id || 'all' }}-${{ github.ref_name }}` prevents overlapping triggers for the same slot while allowing different slots to run independently.
- **Cross-Slot Deduplication:** `daily_orchestrator.py` loads same-day `content_history.json` stories and `used_headlines.json` before selecting a slot's story.
- **Upload Reconciliation:** Preserves pre-upload and post-upload `youtube_uploader.py --reconcile-id` checks before any upload retry.
- **Dry-Run Isolation:** Verified by unit tests (`test_06_dry_run_isolation_and_missed_deadline_policy`) — dry-runs never write `slot_execution_state.json`, `upload_state.json`, or `performance_history.json`.
