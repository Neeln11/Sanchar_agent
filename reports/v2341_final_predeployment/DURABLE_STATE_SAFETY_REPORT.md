# Durable Cross-Run State Safety Report

## Authoritative Distributed Persistence Mechanism
Because ephemeral GitHub runner files and `actions/cache` are NOT authoritative across independent slot runners, durable state is persisted directly to the Git branch via `sync_and_push_durable_state()` in [schedule_manager.py](file:///d:/GTA%206/schedule_manager.py) (called from `persist_durable_state()` in [daily_orchestrator.py](file:///d:/GTA%206/daily_orchestrator.py)).

### Conflict-Free Semantic Merge (`merge_durable_state_snapshots`)
Previously, `git pull --no-rebase -X ours` risked overwriting another runner's concurrent commit on conflict. Now `sync_and_push_durable_state()` fetches `origin/<branch>`, reads all 5 remote JSON state files via `git show`, and performs field-level semantic merging before committing (up to 3 push attempts):
1. `upload_state.json`: Union by episode ID; `UPLOADED` status is never downgraded.
2. `used_headlines.json`: Set union (capped at 1,500).
3. `slot_execution_state.json`: Union by `{date_compact}_{slot_id}` with priority `UPLOADED > SKIPPED_MISSED_WINDOW > RUNNING > FAILED > PENDING`.
4. `content_history.json`: Union `ai_tools` (latest timestamp) + deduplicated `stories`.
5. `performance_history.json`: Union by `video_id`, preserving all window `snapshots` (`1h`, `6h`, `24h`, `72h`, `7d`).

## Verified Failure & Concurrency Scenarios
- Two independent runners on same slot -> blocked by `acquire_slot_reservation()` + GitHub Actions `concurrency` group (`test_05`).
- Two different slots selecting same topic -> blocked by `used_headlines` + same-day `content_history` check.
- Interrupted execution & stale reservation (`> 45m`) -> safely reclaimed (`test_05`).
- Concurrent state updates (Slot 1 + Slot 2 + Analytics Collector) -> zero overwrites (`test_11`).
- Upload success + persistence failure / ambiguous upload -> pre-upload & post-upload `youtube_uploader.py --reconcile-id` prevents duplicate uploads.
- Dry-run isolation -> zero mutations (`test_06`).
