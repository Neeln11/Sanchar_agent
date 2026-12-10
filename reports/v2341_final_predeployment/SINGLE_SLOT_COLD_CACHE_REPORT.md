# Genuine Single-Slot Cold-Cache Cloud Report

- **Run ID:** `48447276016` ([GitHub Actions](https://github.com/Neeln11/Sanchar_agent/actions/runs/48447276016))
- **Commit SHA:** `86f3281` on `v2.3-editorial-intelligence`
- **Slot:** `INDIA_TOP5_2` (`BIZ & TECH`, target `18:00 IST` -> `2026-12-10T12:30:00Z`)
- **Isolated Cache Key:** `hf-models-v234-Linux-indicf5-conformer-cold-v2341-01` (`Cache not found` confirmed; existing production cache untouched)

## Measured Metrics
- **Conclusion:** `success`
- **Queue Delay:** `5s` (`01:18:32Z -> 01:18:37Z`)
- **Dependency Install:** `77s` (`13s` system + `64s` Python)
- **Model Download (`Fetching 404 files`):** `28.5s`
- **Orchestrator Wall Clock:** `5m 03.1s` (Attempt 1/3, `0` retries)
- **Total Job Duration:** `6m 57s` (`01:18:37Z -> 01:25:34Z`)
- **Peak RSS:** `3,627,620 KB` (`3.46 GB`)
- **Quality Score & Coverage:** `94/100`, `100%` mandatory evaluation coverage
- **Cleanup & Isolation:** `REF_VOICE_CLEANUP_VERIFIED_ABSENT`, zero state mutations, zero public uploads

## Lead-Time Assessment
With `6m 57s` cold-cache (1 attempt) and `~16m 20s` worst-case warm-cache (3 attempts, Run `48443562636`), the **30-minute generation lead time remains sufficient** (~`13.7–23m` safety margin).
