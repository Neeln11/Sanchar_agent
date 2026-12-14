# Stage 0.2 — Natural Hindi Script Quality Gate Report

**Branch:** `v2.3-editorial-intelligence`  
**Module:** `hindi_language_gate.py`  
**Wired Into:** `content_brain.py` (`_validate_script_json`, `generate_coherent_hindi_script`), `daily_orchestrator.py`, `quality_gate.py`

## 1. Gate Design (Pre-TTS Validation)
`evaluate_hindi_script_quality()` runs before TTS synthesis and evaluates:
1. **Devanagari & Hindi-Only Policy:** Uses `hindi_only_policy.validate_hindi_only_payload()`, but never accepts a script on Devanagari ratio alone.
2. **Broken Fragments & Orphan Words:** Rejects leading orphan conjunctions/postpositions (`^(?:पर|के|का|की|में|से|को|ने|और|तथा|या|कि)\s+`) left by URL stripping, premature `।` before postpositions (`।\s*(?:की|के|का|...)\s+`) or auxiliaries (`।\s*(?:शामिल है|की जरूरत होती है|...)`), and verbless sentences lacking Hindi finite/auxiliary verb endings (`_sentence_has_finite_verb()`).
3. **Punctuation & Formatting:** Rejects missing terminal punctuation (`।`, `?`, `!`), semicolons (`;`) in spoken narration, ellipses (`...`, `…`), raw URLs, and unnatural TTS commas splitting subjects from numbers (`नदी के पीक प्रवाह, चालीस प्रतिशत`).
4. **Grammar & Agreement:** Rejects feminine-plural mismatches (`योजनाएं ... शुरू हुआ था`), gender mismatches (`लड़की ... आया`, `लड़का ... गई`), and plural number mismatches (`सभी बच्चे ... खेलता है`).
5. **Repetition & Machine-Translation Calques:** Rejects duplicated adjacent words (`अपने अपने`, `और और`, `में में` with Devanagari word boundaries), duplicated sentences, and stiff calques (`सुनिश्चित करने की अपील`, `सुनिश्चित करने के लिए`, `के संदर्भ में प्रभावी ढंग से`).
6. **Semantic & Factual Preservation:** `verify_semantic_preservation()` checks numbers (both digits and Hindi number words), negation cues (`नहीं`, `बिना`, `मत`, standalone `न`), and required named entities.
7. **Optional Free-Tier LLM Fluency Check:** Supports `allow_llm_eval=True` via existing `llm_manager` while keeping deterministic failures fail-closed.

## 2. Verification on All Six Owner-Cited Defective Scripts
All 6 owner-cited examples were rejected (`passed=False`):
1. `"पर फ्री एपीआई की बनाएं और लामा मॉडल को कम समय में जांचें।"` -> `LEADING_ORPHAN_CONJUNCTION_OR_POSTPOSITION`
2. `"फ्री प्लान में फ्री टियर पर डेली टोकन और आरपीएम कैप।"` -> `INCOMPLETE_OR_VERBLESS_SENTENCE:sent_0`
3. `"प्रोडक्शन स्केल के लिए पेड टियर। शामिल है।"` -> `PREMATURE_DANDA_BEFORE_AUXILIARY`, `INCOMPLETE_OR_VERBLESS_SENTENCE:sent_1`
4. `"इसके लिए मुफ्त डेवलपर खाता। की जरूरत होती है।"` -> `PREMATURE_DANDA_BEFORE_POSTPOSITION`, `PREMATURE_DANDA_BEFORE_AUXILIARY`, `INCOMPLETE_OR_VERBLESS_SENTENCE:sent_0`, `LEADING_ORPHAN_CONJUNCTION_OR_POSTPOSITION:sent_1`
5. `"नदी के पीक प्रवाह, चालीस प्रतिशत घट सकते हैं।"` -> `UNNATURAL_COMMA_BEFORE_METRIC`
6. `"अपने अपने ग्रामीण क्षेत्रों में तेजी से विकास कार्यों को सुनिश्चित करने की अपील की गई।"` -> `MACHINE_TRANSLATION_CALQUE`, `DUPLICATED_ADJACENT_WORD`
