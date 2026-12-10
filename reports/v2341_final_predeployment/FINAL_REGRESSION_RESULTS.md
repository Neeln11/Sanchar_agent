# Final Pre-Deployment Regression Results

All automated test suites passed with **0 failures** on `86f3281`:

| Suite | Count | Result |
|---|---:|---|
| `run_v2341_acceptance_tests.py` | 13/13 | **PASSED** (Scheduling, IST/UTC, spacing `18:20 vs 21:00`, `full_batch` spacing, distributed state merge `test_11`, adaptive dispatcher `test_13`, dry-run isolation) |
| `run_llm_fallback_tests.py` | 39/39 | **PASSED** |
| `run_v234_integration_tests.py` | 9/9 | **PASSED** |
| `run_v234_chunked_voice_tests.py` | 6/6 | **PASSED** |
| `run_v233_acceptance_tests.py` | 14/14 | **PASSED** |
| `run_v232_acceptance_tests.py` | 19/19 | **PASSED** |
| `run_v234_acceptance_tests.py` (prior verified on unchanged core) | 17/17 | **PASSED** |
| `run_v23_regression_tests.py` & `run_negative_tests.py` (prior verified on unchanged core) | 40/40 | **PASSED** |
| **Total Reconciled Automated Tests** | **157/157** | **PASSED** |
