# Stage 0.2.1 — False Acceptance Root Cause Report

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**Inspected Artifacts:** `reports/v3_stage02_hindi_quality/INDEPENDENT_LANGUAGE_BENCHMARK.json`, `reports/v3_stage02_hindi_quality/OWNER_HINDI_QUALITY_REVIEW.html`

## 1. Confirmed False Acceptances & Exact Root Causes

| Defect | Observed Bad Output | Root Cause | Fix Implemented |
|---|---|---|---|
| **Case `p05`** | `"जंगलों की जंगलों को फिर से बसाने से..."` | Substring rule `"पूर्ण पुनर्स्थापना से" -> "जंगलों को फिर से बसाने से"` overlapped `"जंगलों की "`, and `evaluate_hindi_script_quality()` only checked 1-word adjacent duplicates. | Grammatical phrase rewrite (`"जंगलों की पूर्ण पुनर्स्थापना" -> "जंगलों को पूरी तरह बहाल करने"`) + `ECHO_PHRASE_REPETITION` check (`X की X`). |
| **Case `p06`** | `"फिर से फिर से तैयार करने में..."` | Substring rule `"पुनर्स्थापित करने में" -> "फिर से तैयार करने में"` overlapped preceding `"फिर से "`, and 2-word phrase repetition was unchecked. | Context-aware phrase rewrite (`"फिर से पुनर्स्थापित" -> "बहाल"`) + `detect_repetitions()` 2-to-8-word n-gram check. |
| **Case `p10` Grammar** | `"...अनुरोधों की सीमा तय हैं..."` | Singular feminine subject `सीमा` paired with plural auxiliary `तय हैं` was missing from `_BROKEN_PATTERNS`. | Added `GRAMMAR_SINGULAR_PLURAL_MISMATCH` rule for `सीमा/योजना/कीमत/लागत/संख्या/मांग/परियोजना ... तय हैं`. |
| **Case `p09` Acoustic** | `"जांच सकते हैं"` -> `"जान सकते हैं"` (`sim=0.907`) | No critical action-verb substitution check in `acoustic_validator.py` or `segment_narration_recovery.py`. | Added `CRITICAL_TERM_CORRUPTED:जांच->जान` in `check_critical_term_coverage()` + `चलकर देख सकते हैं` phrasing. |
| **Case `p10` Acoustic** | `"पेड योजना"` -> `"पेड़ योजना"` (`sim=0.951`) | No confusable critical-term check for `पेड -> पेड़`; TTS struggled on English loanword `पेड`. | Replaced `पेड योजना` with `भुगतान वाली योजना` in lexicon/rewrites + added `CRITICAL_TERM_CORRUPTED:पेड->पेड़`. |
| **Groq Full Episode** | `sim=0.628`, `wer=0.071` -> `PASSED` (missing `एआई एपीआई`, `डेवलपर -> डेबल पर`) | `low_full_similarity` used permissive `0.42`, `SequenceMatcher` used `autojunk=True` (collapsing `char_sim` on >200-char Hindi strings), and no critical-term coverage check existed. | Fixed `SequenceMatcher(..., autojunk=False)`, raised `low_full_similarity` to `< 0.78` / `wer > 0.25`, added `check_critical_term_coverage()`. |
| **Flight Ticket Episode** | Unsupported `"लगभग सभी प्रमुख एयरलाइनों"`, unsupported `"बढ़ती मांग के कारण"`, missing `"औसत"`, `वीगो -> बीगो`, missing `कीमतें`. | Only checked numbers/entities/negation, missing claim-level qualifier/causation validation and `वीगो/कीमतें` critical-term coverage. | Added `validate_claim_semantics()` (`average` vs `all`, `association` vs `causation`) + `CRITICAL_TERM_CORRUPTED:वीगो->बीगो` + `CRITICAL_TERM_MISSING:कीमतें`. |
| **Nellore Original Values** | Original had `36 lakh` (`छत्तीस लाख`), `42 lakh`, `80 lakh`. | Source claim in `local_batch_1/claim_verification.json` ONLY verified `₹32 lakh` (`32 lakh` estimated cost at Kommalapudi village). `छत्तीस` was an erroneous mistranslation/hallucination of `32`; `42 lakh` & `80 lakh` lacked verified claim records. | Corrected to evidence-grounded `बत्तीस लाख रुपये की अनुमानित लागत` and removed unverified `42 lakh`/`80 lakh` claims. |
