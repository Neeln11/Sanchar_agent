# Stage 1.1.1 — Artifact Reconciliation Report

**Authoritative SHA:** `c13b50af05c97893a727d9fbe00fd52d224f2840` (`origin/main` untouched: `7d3314a3cc403cd3b6dc75cca7c12a20970a4f0c`)

## Commit Provenance
- `84cd975`: Boundary diagnostics, Hindi-only leak, uncertainty overclaim, topic identity, duration floor, 66/66 tests, independent benchmark PASSED.
- `f1ebcaf`: Capitalized common-English guard, 9/9 scripts & videos rendered, 67/67 tests.
- `6aaefa9`: Source-level factual audit, chronology/smell/survival/overgen guards, loanword nukta fix (`पेड ≠ पेड़`), 79/79 tests.
- `c13b50a`: `ch04_pos` verb fix, 40-case Challenge V2 PASSED (`19/20`, `20/20`), prior 20-case challenge `20/20`, regenerated Roman Scrolls & 146k Tools.

## Reconciled Disk MP4 Artifacts (`EXECUTION_LEDGER.json`)
All 9 `*_final.mp4` hashes and `ffmpeg` durations synced directly from disk (fixed 4 stale hash mismatches caught in `s111_auto_a1`, `s111_auto_b1`, `orig_replay_sparks`, and `orig_replay_146k_tools` `35.40s` vs old `38.67s`):

| File | Duration (`ffmpeg`) | Resolution | SHA-256 Prefix | Role |
|---|---|---|---|---|
| `s111_auto_a1_final.mp4` | `35.40s` | `1080×1920` | `6f8eeafac9b7b906` | Current candidate (needs `ये जीव` script regen) |
| `s111_auto_b1_final.mp4` | `37.27s` | `1080×1920` | `1b7b6d1064a56387` | Current candidate (confirmed `सीसे→शीशे` & `एक्स-रे`) |
| `s111_auto_a2_final.mp4` | `33.03s` | `1080×1920` | `81c9346fd141396e` | Current candidate (needs smell-fix regen) |
| `s111_auto_b2_final.mp4` | `49.67s` | `1080×1920` | `a6ef75e4aa7ac3c0` | Current candidate (needs overgen-fix regen) |
| `orig_replay_sparks_final.mp4` | `40.90s` | `1080×1920` | `5bda81b47eb05da7` | Current candidate (newer than archived `44.30s`) |
| `orig_replay_tardigrades_final.mp4` | `36.17s` | `1080×1920` | `35a1338d4fe2a33a` | Current candidate (needs conditional regen) |
| `orig_replay_146k_tools_final.mp4` | `35.40s` | `1080×1920` | `b965ae39c52dc510` | Current candidate (reconciled from stale `38.67s`) |
| `s111_unseen_a1_final.mp4` | `42.00s` | `1080×1920` | `aa3e6b12cdddd647` | Current candidate (entity=galaxy) |
| `s111_unseen_b1_final.mp4` | `39.23s` | `1080×1920` | `ccf57fd081626e6c` | Current candidate (needs `चौवन करोड़` phrasing) |

**Archived / Excluded (never eligible for approval):**
- `s111_auto_b1_over60s_orig.mp4` (`62.63s`, `dbfb66479045815a`)
- `s111_auto_b1.mp4` (`40.70s`, `cfbea549fa1526df`, Sleep Habits replacement — health-adjacent, excluded)
- `s111_auto_a1.mp4` (`43.47s`, `70191c701d7757d6`, superseded `enigmatic cosmic` draft)
- `orig_replay_sparks.mp4` (`44.30s`, `987cce7262d249c1`, superseded `125B yr` draft)
