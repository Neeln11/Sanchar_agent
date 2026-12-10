# Distributed State Verification (Phase 2)

- **Pre-Generation Reservation:** `daily_orchestrator.py` acquires `slot_execution_state.json` (`status=RUNNING`, unique `exec_id`) and immediately calls `sync_and_push_durable_state()` in production `single_slot` mode **before** story/TTS/render generation begins.
- **Conflict-Free Semantic Merge:** `merge_durable_state_snapshots()` merges `upload_state`, `used_headlines`, `slot_execution_state`, and `content_history` at field level without `-X ours` overwrites.
- **Upload Reconciliation:** Preserves pre-upload and post-upload `youtube_uploader.py --reconcile-id`.
- **Concurrency:** Per-slot concurrency group (`fact-engine-${{ inputs.execution_mode }}-${{ inputs.slot_id }}-${{ github.ref_name }}`) with `cancel-in-progress: false`.
