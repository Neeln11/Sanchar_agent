# Narration Validation Architecture (V2.3.4.2)

## 1. End-to-End Verification Pipeline
`acoustic_validator.validate_rendered_audio()` evaluates both clean narration (`*_clean_voice.wav` + `*_clean_segments.json`) and final mixed MP4 audio (`*_mixed_audio.wav` with BGM & SFX) using `ai4bharat/indic-conformer-600m-multilingual` (RNNT primary, CTC fallback on short/empty segments) on CPU ONNX.

## 2. Complementary Narration Metrics (`compute_narration_metrics`)
- **Character & Word Similarity / WER / CER:** Blended similarity (`0.5 * char_sim + 0.3 * word_sim + 0.2 * overlap`), `wer`, `cer`, and `word_overlap` after normalizing Hinglish tech terms (`_normalize_for_narration_compare`).
- **Localized Gibberish / Dropped Clause (`max_corrupted_word_run`):** Flags runs of `>= 6` consecutive expected words with `< 0.35` sequence match (catches raw-English TTS garbling such as the Dec 10 Ollama segment).
- **Entity & Role Pronunciation (`entity_role_mismatches`):** Detects 1–5 word content substitutions (`SequenceMatcher < 0.40` locally and `< 0.72` anywhere in transcript, excluding Hindi stopwords), catching wrong organizations/locations/roles (e.g., `नासा` vs `इसरो`, `JSW` vs `जजक`, `Free tier` vs `श्री एयर`).
- **Segment-Level Intelligibility (`unintelligible_segments`):** Fails any segment `>= 12` chars with `< 3` chars transcribed or segment similarity `< 0.35` (catches Romanized Hinglish or silent/corrupted TTS).
- **Negation Parity:** Verifies `has_negation_cue()` per-segment against `seg["expected_text"]` (even on non-numerical sentences) and at the full-script level.
- **Repetition & Trailing Speech:** Fails on `>= 2` occurrences of 5-word n-grams (`>= 16` words) or unexpected speech detected after the final subtitle/segment boundary (`unexpected_trailing_speech`).
- **Numerical Manifest Consistency:** Validates `source_value`, `unit`, `sentence_id`, `audio_start_sec`, `audio_end_sec`, `raw_asr_transcript`, `recognized_value`, `recognized_unit`, and `verification_verdict` per claim.
