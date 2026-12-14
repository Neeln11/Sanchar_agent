# Stage 0.2.1 — Critical-Term Acoustic Validation & Pronunciation Report

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**Modules:** `acoustic_validator.py`, `segment_narration_recovery.py`

## 1. Exact Root Cause of `similarity=0.628, wer=0.071` Anomaly
- In `acoustic_validator.compute_narration_metrics()`, Python's `difflib.SequenceMatcher(None, exp_n, obs_n)` defaulted to `autojunk=True`.
- On Hindi narration strings longer than 200 characters, `SequenceMatcher` treated frequent Devanagari characters (spaces, `ा`, `े`, `ी`, `क`, `र`) as junk, collapsing `char_sim` to `0.414` on a 98.3% character-identical transcript (`autojunk=False` yields `char_sim=0.983` and `blended similarity=0.961`).
- Simultaneously, `low_full_similarity` had a permissive `< 0.42` threshold, so genuine critical-term omissions (`एआई एपीआई`) and confusable substitutions (`डेवलपर -> डेबल पर`, `पेड -> पेड़`, `जांच -> जान`, `वीगो -> बीगो`) were not blocked.

## 2. Implemented Hardening
1. **`autojunk=False` & Stricter Thresholds:** `SequenceMatcher(..., autojunk=False)` in `compute_narration_metrics()`; `low_full_similarity` raised to `similarity < 0.78` or `wer > 0.25` or `max_corrupted_word_run >= 4`.
2. **Critical-Term Coverage Gate (`check_critical_term_coverage()`):** Explicitly checks brands, locations, technical terms, numbers/units, action verbs, and confusable pairs (`जांच->जान`, `पेड->पेड़`, `वीगो->बीगो`, `डेवलपर->डेबल`, `एपीआई`, `एआई`, `कीमतें`, `ग्रॉक`, `नेल्लोर`, `कोम्मलापुडी`, etc.).
3. **RNNT + CTC + Bounded Segment Recovery:** `segment_narration_recovery.validate_segment_audio()` cross-checks with CTC if RNNT reports a critical-term mismatch and triggers bounded targeted repair (max 2 extra attempts) ONLY on the failed segment; unresolved segments fail-closed.
4. **Pronunciation Hardening Without Phonetic Corruption:**
   - Replaced `पेड योजना` with `भुगतान वाली योजना` (eliminating `पेड -> पेड़`).
   - Separated consecutive acronyms in `04_FREE_AI_TOOL` into natural sentences (`मुफ्त में एआई मॉडल इस्तेमाल करना चाहते हैं...` + `एपीआई कुंजी प्राप्त करके...`).
   - Preserved `कोम्मलापुडी` in `display_hi` and `tts_hi` (`कोम्मलापुडी,`), normalizing ASR's `कोमलापोडी` (`>=0.80` proper-village fuzzy match) only in `check_critical_term_coverage()`, while keeping `human_approval_status: "PENDING"`.
