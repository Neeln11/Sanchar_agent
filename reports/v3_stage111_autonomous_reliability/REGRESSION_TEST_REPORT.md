# Stage 1.1.1 — Regression Test Report (84/84 PASSED)

**Total:** **`84/84` PASSED** across **11** automated test suites.

| Suite | Passed / Total | Focus |
|---|---|---|
| `run_stage111_sync_tests.py` | **5/5** | Stale hash blocks approval, missing factual audit blocks approval, ledger/manifest sync, `media_sha256` populated, regression count `>=79` |
| `run_stage111_factual_tests.py` | **12/12** | Chronology, smell hallucination, conditional survival, overgeneralization, nukta (`तेज़`/`तेज`), media SHA |
| `run_stage111_revision_tests.py` | **18/18** | Feedback-guided revision, boundary diagnostics, English leak (incl. capitalized `Enigmatic Cosmic`), topic identity |
| `run_stage111_tests.py` | **7/7** | Numeric normalizer, Unicode, no `[:600]` truncation, live LLM IDs, lexicon guards, RL uncertainty |
| `run_stage11_tests.py` | **5/5** | Stage 1 owner approval intact, title coverage, duration 30–60s, RL taxonomy, privacy |
| `run_stage1_tests.py` | **7/7** | Decision record isolation, reward versioning, hard gate, bandit rollback, privacy |
| `run_stage021_hardening_tests.py` | **5/5** | Repetition, critical-term corruption (**`पेड` ≠ `पेड़` preserved**), claim semantics |
| `run_stage02_hindi_quality_tests.py` | **6/6** | Broken Hindi rejection, lexicon context, semantic preservation |
| `run_stage01_reliability_tests.py` | **5/5** | Segment recovery cases A/B/C, bounded retries, privacy |
| `run_stage0_foundation_tests.py` | **7/7** | Hindi-only policy, `U+2011`, concurrent reservation, benchmark failure propagation |
| `run_v2342_acceptance_tests.py` | **7/7** | TTS sanitization, acoustic repair, repetition, quality gate hard fail |

## Benchmark Status (All Targets Passed)
- Independent 40-case Challenge V2 (`FINAL_INDEPENDENT_CHALLENGE_V2_RESULTS.json`): **`19/20` valid (`95.0%`), `20/20` defective rejected (`0` false accepts)**
- Prior 20-case Targeted Challenge (`TARGETED_HELD_OUT_CHALLENGE_RESULTS.json`): **`10/10` valid (`100.0%`), `10/10` defective rejected (`0` false accepts)**
- Prior 60-case Frozen Acceptance (`FINAL_INDEPENDENT_ACCEPTANCE_BENCHMARK.json`): **`19/20` valid, `30/30` defective, `5/5` valid audio, `5/5` defective audio**
