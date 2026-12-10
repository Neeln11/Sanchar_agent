# V2.3.3 Safe Deployment & Rollback Plan

1. Resolve `INCONCLUSIVE` ASR recognition on historical years (`1971`) / 5-digit numbers (`16,649`) by evaluating an independent Hindi Wav2Vec2/Whisper backend or year-specific verbalization checks.
2. Re-run `python -m dotenv -f .env run --override -- python -u daily_orchestrator.py --dry-run --strict-eval` until 4/4 achieve `gate_state=PASSED`.
3. Push `v2.3-editorial-intelligence` and run strict GitHub Actions `workflow_dispatch` (`dry_run: true`, `strict_eval: true`).
4. Merge `--no-ff` into `main` only after 4/4 cloud acceptance; rollback reference remains `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca` (`git revert -m 1 <merge_sha>`).
