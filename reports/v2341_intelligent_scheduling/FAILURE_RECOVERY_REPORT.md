# Missed Deadline & Failure Recovery Report (Phase 10)

- **Missed Window Policy (`resolve_slot_publish_policy`):**
  - Before `target_ist - 2m` -> `scheduled` (`publishAt` UTC).
  - Within `grace_period_minutes` (`20m`) AND `>= 180m` before next enabled slot -> `late_immediate`.
  - Past `20m` grace OR `< 180m` before next slot -> `SKIPPED_MISSED_WINDOW` (logged & recorded; never batches delayed Shorts together).
- **Stale Execution Recovery:** `RUNNING` reservations older than `45` minutes (`STALE_EXECUTION_MINUTES`) are automatically reclaimed on next trigger.
- **LLM / TTS / ASR / Quality Failures:** Bounded retries with Groq/Gemini circuit breakers (`llm_client.py`), IndicConformer RNNT+CTC verification, and fail-closed `sys.exit(1)` without public upload.
- **Emergency Pause & Rollback:** `paused: true` in `publication_schedule.json` halts all slot executions; `rollback_schedule()` restores the previous validated config.
