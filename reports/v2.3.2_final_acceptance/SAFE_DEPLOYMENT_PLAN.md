# V2.3.2 Safe Deployment Plan

1. Resolve Hindi/Urdu ASR numeric verification on Slots 1–3 (e.g., force Devanagari/Latin script or spell out large multi-digit numbers cleanly in Hindi TTS + verify `base`/`small` recovery).
2. Re-run `python -m dotenv -f .env run --override -- python -u daily_orchestrator.py --dry-run --strict-eval` until all 4 episodes achieve `gate_state=PASSED`.
3. Push `v2.3-editorial-intelligence` and run GitHub Actions `workflow_dispatch` (`dry_run=true`, `strict_eval=true`, `publish_time_ist="17:00"`).
4. Only after cloud acceptance passes 4/4, merge `--no-ff` into `main` (preserving `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca` rollback reference).
