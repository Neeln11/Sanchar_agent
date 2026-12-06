# Final Test Results — V2.3.1

| Suite | Command | Total | Passed | Failed | Skipped |
|---|---|---:|---:|---:|---:|
| **V2.3.1 Regression Suite** | `python run_v23_regression_tests.py` | 22 | **22** | 0 | 0 |
| **Negative Quality Gate Suite** | `python run_negative_tests.py` | 16 | **16** | 0 | 0 |
| **Total** | — | **38** | **38** | **0** | **0** |

## New V2.3.1 Tests Added & Verified
- `16_missing_llm_and_acoustic_no_full_marks` (`llm_pts == 0`, `acoustic_pts == 0`, `mandatory_eval_complete == False`, `coverage < 100%`)
- `17_critical_narration_mismatch_blocked`
- `18_excessive_duration_flagged`
- `19_cta_button_overflow_rejected`
- `20_dry_run_external_write_prevention`
- `21_persistent_state_and_concurrency_protection`
- `22_cloud_api_403_handled_gracefully`
