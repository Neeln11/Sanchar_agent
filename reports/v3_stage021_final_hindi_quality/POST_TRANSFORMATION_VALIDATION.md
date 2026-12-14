# Stage 0.2.1 — Post-Transformation Validation Report

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**Function:** `hindi_language_gate.validate_all_transformation_boundaries()`

## 1. Transformation Boundaries Validated
Every script passes through mandatory validation with exact 16-char SHA-256 hashes recorded at each boundary:
1. `initial_narration` (raw Hindi input)
2. `simplified_narration` (after `simplify_to_natural_hindi()` grammatical phrase rewrites)
3. `display_hi` (context-aware lexicon in `display` mode; no phonetic respellings or TTS commas)
4. `tts_hi` (context-aware lexicon in `tts` mode + `sanitize_tts_hindi()`; allows legitimate TTS-only metric pauses while blocking grammatical corruption, repetitions, or entity loss)
5. `captions_hi` (audio-aligned Hindi captions matching `display_hi`)
6. `repair_candidate` (optional, when `segment_narration_recovery` generates a repair attempt)

## 2. Invariants Enforced
- **Idempotency:** `build_script_representations(reps["display_hi"])["display_hi"] == reps["display_hi"]` verified (`idempotent=True` on all 4 episodes and all 20 held-out valid scripts).
- **Non-Degradation Guarantee:** A previously valid `initial_narration` is blocked (`all_passed=False`) if lexicon or simplification processing introduces any defect or drops a required entity.
- **Multi-Word & Reduplication Safety:** `detect_repetitions()` rejects adjacent word duplicates, 2-to-8-word phrase/overlapping repetitions (`फिर से फिर से`, `इसके लिए इसके लिए`, `मुफ्त योजना में मुफ्त योजना में`), skipped-postposition echoes (`जंगलों की जंगलों`), and duplicated sentences, while preserving legitimate Hindi reduplications (`अलग-अलग`, `धीरे-धीरे`, `अपने-अपने`, `सुबह-सुबह`, etc.).
