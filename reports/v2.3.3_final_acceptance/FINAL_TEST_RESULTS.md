# V2.3.3 Final Automated Test Results

All 5 deterministic automated test suites (mocked API/ASR unit & integration tests):
- [`run_v23_regression_tests.py`](file:///d:/GTA%206/run_v23_regression_tests.py): **24/24 passed**
- [`run_negative_tests.py`](file:///d:/GTA%206/run_negative_tests.py): **16/16 passed**
- [`run_llm_fallback_tests.py`](file:///d:/GTA%206/run_llm_fallback_tests.py): **39/39 passed**
- [`run_v232_acceptance_tests.py`](file:///d:/GTA%206/run_v232_acceptance_tests.py): **19/19 passed**
- [`run_v233_acceptance_tests.py`](file:///d:/GTA%206/run_v233_acceptance_tests.py): **14/14 passed**
- **Total Automated Tests**: **112/112 passed** (0 failed, 0 skipped)

Real-audio benchmark ([`run_real_audio_benchmark.py`](file:///d:/GTA%206/run_real_audio_benchmark.py)):
- **52 real Edge-TTS clips** (`40` positive + `12` negative): **0.0% false acceptance rate** (`0/12`), **62.5% positive acceptance** (`25/40`), `8.11s` avg runtime.
