# Stage 1.1.1 — Boundary Diagnostics Report

## Root Cause Found
`hindi_language_gate.validate_all_transformation_boundaries()` returns boundary dicts keyed by **`"stage"`** (`initial_narration`, `simplified_narration`, `display_hi`, `tts_hi`, `captions_hi`, `repair_candidate`), `"sha256"`, `"passed"`, and `"defects"`.
Previously, `script_revision_controller.evaluate_script_candidate()` read `b.get("boundary", "unknown")`, emitting:
`BOUNDARY_FAILED:['unknown', 'unknown', 'unknown', 'unknown', 'unknown']`.

## Fix Applied (`script_revision_controller.py`)
- Now iterates over failing dicts (`not b.get("passed", True)`) and emits structured errors `BOUNDARY[<stage>]:<defect>`.
- Unclassified failures remain **fail-closed** (`repairable: False`, `severity: "CRITICAL"`).
- Non-idempotency emits explicit `BOUNDARY[idempotency]:TRANSFORMATION_NOT_IDEMPOTENT`.

## Verification
- Verified by `test_13_real_boundary_validator_no_unknown_error` in `run_stage111_revision_tests.py` (uses the real `validate_all_transformation_boundaries()` function — zero `'unknown'` errors!).
