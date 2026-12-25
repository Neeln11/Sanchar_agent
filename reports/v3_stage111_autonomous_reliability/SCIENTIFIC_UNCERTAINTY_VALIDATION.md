# Stage 1.1.1 — Scientific Uncertainty & Overclaim Validation

## Confirmed Overclaims in `orig_replay_sparks`
- Source evidence states tiny sparks *"may have started life on Earth"*.
- Generated script overstated certainty:
  - `"ये छोटे विद्युत चिंगारे पृथ्वी पर जीवन की शुरुआत के लिए ज़रूरी थे।"`
  - `"यह अत्यंत पतली कार्बन परत ही वह छिपा रहस्य है जो जीवन की उत्पत्ति को समझाता है।"`

## Fix Applied (`hindi_language_gate.py` & `script_revision_controller.py`)
- Added `UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM` check in `check_scientific_and_editorial_quality()` when source evidence contains hedging language (`may have`, `might`, `could`, `suggests`, `possible`, `hypothesis`, `may contribute`, `possibly`).
- Updated `script_revision_controller.evaluate_script_candidate()` to pass `evidence_text` directly into `evaluate_hindi_script_quality()` (previously passed `""`).

## Verification
- `test_15_scientific_uncertainty_overclaim_caught` (`run_stage111_revision_tests.py`): PASS.
- `ud02` and `ud03` in `FINAL_INDEPENDENT_ACCEPTANCE_BENCHMARK.json`: REJECTED.
- **Note:** Existing `orig_replay_sparks.mp4` is flagged `NEEDS_REVISION` for uncertainty wording and grammar (`ये छोटे विद्युत चिंगारे` agreement).
