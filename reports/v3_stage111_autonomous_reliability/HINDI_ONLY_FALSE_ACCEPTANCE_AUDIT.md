# Stage 1.1.1 — Hindi-Only False Acceptance Audit

## Confirmed Leak in `s111_auto_a1`
- Script contained: `"यह आश्चर्यजनक वैज्ञानिक संबंध इन enigmatic cosmic वस्तुओं के कथित गायब होने के रहस्य को समझाने में मदद कर सकता है।"`
- ASR transcript rendered: `"इन एडम वस्तुओ"`
- **Root Cause:** `hindi_only_policy.py` only rejected **`>3` consecutive ASCII words** (`{3,}`), and overall Devanagari ratio stayed above `0.85` due to surrounding Hindi text.

## Fix Applied (`hindi_only_policy.py`)
- Added lowercase ordinary English word detection (`\b[a-z]{3,}\b`) on strict Hindi surfaces (`narration`, `captions`, `dialogue`, `title`) while preserving:
  - Capitalized proper nouns (e.g., `Aditya`)
  - Approved acronyms/symbols in `ALLOWED_EXCEPTIONS` (`ISRO`, `NASA`, `AI`, `API`, `DNA`, `RNA`, `CO2`, `O2`, `UV`, etc.)

## Verification
- `test_14_hindi_only_rejects_enigmatic_cosmic_leak` (`run_stage111_revision_tests.py`): PASS.
- `test_01_hindi_only_policy_accepts_natural_hindi_with_tech_exceptions` (`run_stage0_foundation_tests.py`): PASS.
- `ud01` in `FINAL_INDEPENDENT_ACCEPTANCE_BENCHMARK.json`: REJECTED.
- **Note:** Existing `s111_auto_a1.mp4` is flagged `NEEDS_REGENERATION` (NOT approved for publication) until re-rendered without English leakage.
