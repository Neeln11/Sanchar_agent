# Cloud & Local Performance Benchmark (V2.1)

## Observed Local End-to-End Dry-Run Timing
- **Command:** `python "D:\GTA 6\daily_orchestrator.py" --dry-run`
- **Start / End:** `2026-12-04 18:46:39` to `2026-12-04 18:50:12` (**3 min 33 sec / 213s total** for all 4 slots + Quality Gate verification)
- **Per-Slot Breakdown (from `Viral_Clips/Metadata/daily_run.log`):**
  - RSS & context fetch + planning: `30s` (`18:46:39` -> `18:47:09`)
  - Slot 1 (`DAILY_20261204_01_INTL_TOP5`, `66.57s` video): `47s` (`18:47:09` -> `18:47:56`, score `94/100`)
  - Slot 2 (`DAILY_20261204_02_INDIA_TOP5_1`, `65.13s` video): `55s` (`18:47:56` -> `18:48:51`, score `98/100`)
  - Slot 3 (`DAILY_20261204_03_INDIA_TOP5_2`, `77.07s` video): `52s` (`18:48:51` -> `18:49:43`, score `94/100`)
  - Slot 4 (`DAILY_20261204_04_FREE_AI_TOOL`, `34.40s` video): `29s` (`18:49:43` -> `18:50:12`, score `94/100`)

## GitHub Actions Cloud Workflow Status
- **Workflow File:** `.github/workflows/daily_fact_engine.yml` (`ubuntu-latest`, `timeout-minutes: 45`, `workflow_dispatch` with `dry_run` input)
- **Cloud Dispatch Status:** **Not run from this machine** (`gh` CLI is not installed locally). Branch `v2-editorial-upgrade` is pushed to `origin` so `workflow_dispatch` (`ref: v2-editorial-upgrade`, `dry_run: true`) can be triggered directly in GitHub Actions UI.
- **Headroom:** Local full 4-video render + Quality Gate takes `~3.5 minutes`, well inside the `45-minute` GitHub Actions job timeout.
