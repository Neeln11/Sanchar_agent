# Deployment & Rollback Plan — V2.3 Pre-Merge Validation

## 1. Branch & Rollback Reference
- **Development Branch:** `v2.3-editorial-intelligence` (`4b832661d6266761c000438246b77a63d485f24d`)
- **Production `main` (Unchanged):** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca`
- **Preserved Rollback Commit:** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca`

## 2. Pre-Merge Steps (Awaiting Explicit Approval)
1. *(Recommended before merging)* Run one GitHub Actions `workflow_dispatch` dry-run on branch **`v2.3-editorial-intelligence`** (`dry_run: true`) to verify `GEMINI_API_KEY` / `GROQ_API_KEY` live LLM review on `ubuntu-latest`.
2. Merge `v2.3-editorial-intelligence` -> `main`:
   ```bash
   git checkout main
   git pull origin main
   git merge --no-ff v2.3-editorial-intelligence -m "Merge V2.3: Editorial Intelligence & Quality Assurance Upgrade"
   git push origin main
   ```
3. Keep `cron-job.org` at **4:45 PM IST (`11:15 UTC`)** with `{"ref":"main","inputs":{"dry_run":false,"publish_time_ist":"17:00"}}`.

## 3. Rollback Procedure
```bash
git checkout main
git reset --hard 78b5e59f017e6b5a7f16ad3bd3ad50184b527dca
git push --force-with-lease origin main
```
