# Final Commit Reconciliation (V2.3.4.1 Pre-Deployment)

## Exact Branch & Commit SHAs
- **Local & Remote Development (`v2.3-editorial-intelligence` / `origin/v2.3-editorial-intelligence`):**
  - Prior cloud-tested candidate: `15e5997` (4/4 warm-cache `single_slot` cloud runs passed).
  - Prior report-only commit: `20d0af4` (`git diff --stat 15e5997..20d0af4` = 20 files in `reports/v2341_intelligent_scheduling/` ONLY; zero code/dependency/workflow/schedule changes).
  - Final verified candidate: `86f3281` (adds conflict-free `merge_durable_state_snapshots` + `sync_and_push_durable_state`, `full_batch` spacing safety, `cache_salt` + `analytics_only` cloud test inputs, and 3 new tests in `run_v2341_acceptance_tests.py`).
- **Remote Production (`origin/main`):** `78b5e59f017e6b5a7f16ad3bd3ad50184b527dca` (includes automated bot commits `37dbf08`, `064ea49`, `78b5e59` on top of V2.2 merge).
- **Local Production (`main`):** `248025719e1021e274df4fac27091558070850bb` (V2.2 merge commit; local `main` was intentionally left untouched and not fast-forwarded to `origin/main` during V2.3/V2.3.4/V2.3.4.1 work).

`main` and `origin/main` remain **100% untouched**.
