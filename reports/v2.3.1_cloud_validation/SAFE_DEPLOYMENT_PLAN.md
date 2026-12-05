# Safe Deployment & Non-Destructive Rollback Plan — V2.3.1

## 1. Branch & Commit References
- **Development Branch:** `v2.3-editorial-intelligence`
- **Production `main` (Untouched):** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca`

## 2. Deployment Procedure (Only After Final Approval)
```bash
git checkout main
git pull origin main
git merge --no-ff v2.3-editorial-intelligence -m "Merge V2.3.1: Stabilization, Scoring Integrity, Acoustic Validation & Cloud Dry-Run"
git push origin main
```

## 3. Non-Destructive Rollback Procedure (No `reset --hard` or `force-push`)
If any issue appears after merging into `main`, revert the merge commit non-destructively so repository history and durable upload records (`upload_state.json`, `content_history.json`, `performance_history.json`) are preserved:
```bash
git checkout main
git pull origin main
git revert -m 1 <MERGE_COMMIT_SHA> --no-edit
git push origin main
```
*(Never use `git reset --hard`, `git push --force`, or `git push --force-with-lease` on `main`.)*
