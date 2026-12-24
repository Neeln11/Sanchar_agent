# Stage 1.1.1 — Hindi Numeric Normalization & Transcript Truncation Report

## 1. Deterministic Hindi Numeric Normalizer (`hindi_numeric_normalizer.py`)
- Reuses `hindi_numbers.py` (`verbalize_int_hi`, `verbalize_year_hi`, `verbalize_number_hi`).
- Normalizes Indian & international commas (`146,000 वर्ष` & `1,46,000 वर्ष` -> `एक लाख छियालीस हजार वर्ष`), decimals (`14.78%` -> `चौदह दशमलव सात आठ प्रतिशत`), years (`1971 में` -> `उन्नीस सौ इकहत्तर में`), currency (`₹500` -> `पांच सौ रुपये`), negatives (`-5°C` -> `माइनस पांच डिग्री सेल्सियस`), ranges (`10-20%` -> `दस से बीस प्रतिशत`), approximations (`~500` -> `लगभग पांच सौ`), and Unicode punctuation (`U+2010–U+2015`, NBSP, zero-width spaces; optional ZWNJ preservation for display).
- Wired into `hindi_language_gate.build_script_representations()`, `content_brain.sanitize_tts_hindi()`, and `autonomous_discovery.py`.
- Zero-digit invariant verified on BOTH live autonomous episodes (`digits_in_tts=False`).

## 2. Narration Transcript Truncation Root Cause
- **Confirmed:** NOT audio truncation. `acoustic_validator.py` previously sliced `transcript[:600]` at lines 595 and 724.
- **Fixed:** Both `[:600]` slices removed; regression test `test_no_transcript_600_truncation` enforces this permanently.
- **Live Verification:**
  - `s111_auto_a1`: `TTS_LEN=639`, `TRANSCRIPT_LEN=616` (full ending preserved!)
  - `s111_auto_b1`: `TTS_LEN=877`, `TRANSCRIPT_LEN=860` (full ending preserved!)
