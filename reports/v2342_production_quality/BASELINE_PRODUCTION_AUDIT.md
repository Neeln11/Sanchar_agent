# V2.3.4.2 Baseline Production Audit (Phase 0)

- **Development Branch (`v2.3-editorial-intelligence`):** Synced with `origin/main` (`494e646bb90247c784f06a465440f2d60cce2551`; prior code commit `cb02a948951f35585a2d8571a39cbc2de482af4f`).
- **Production Branch (`main`):** Untouched at `cb02a948951f35585a2d8571a39cbc2de482af4f` (`origin/main` at `494e646` with Dec 10 bot state).
- **Stale `RUNNING` Reservations on `origin/main`:** `20261210_INDIA_TOP5_1` (`07:03:42Z`) and `20261210_INDIA_TOP5_2` (`12:03:49Z`) remained `"RUNNING"` because failed runs did not push `"FAILED"` before `sys.exit(1)`.
- **Safety Recommendation:** Temporarily pause live publication (`publication_schedule.json` `paused: true`) if unintelligible TTS risk is unacceptable before V2.3.4.2 merges; kept `analytics_collector.yml` operational and `main` untouched.
