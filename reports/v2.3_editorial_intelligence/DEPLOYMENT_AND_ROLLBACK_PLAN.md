# Deployment and Rollback Plan — V2.3 (`v2.3-editorial-intelligence`)

## 1. Branch & Rollback State
- **Development Branch:** `v2.3-editorial-intelligence`
- **Production `main` (Untouched):** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca` (V2.2 merge `2480257` + Dec 5 state commit `78b5e59`)
- **Rollback Commit Reference:** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca`

## 2. Important Pre-Approval Notice
- **Scheduled Run Warning:** `cron-job.org` is currently scheduled for **4:45 PM IST (`11:15 UTC`)** daily on `main`. Until you approve merging `v2.3-editorial-intelligence` into `main`, `main` will continue running V2.2. If you want to pause V2.2 runs while reviewing V2.3, toggle **Enable job** OFF in `cron-job.org`.

## 3. Deployment Steps (Only After Your Approval)
```bash
git checkout main
git pull origin main
git merge --no-ff v2.3-editorial-intelligence -m "Merge V2.3: Editorial Intelligence & Quality Assurance Upgrade"
git push origin main
```

## 4. Emergency Rollback
```bash
git checkout main
git reset --hard 78b5e59f017e6b5a7f16ad3bd3ad50184b527dca
git push --force-with-lease origin main
```
