# Stage 0.2 — Pronunciation Dictionary & 17-Word IndicF5 Investigation Report

**Branch:** `v2.3-editorial-intelligence`  
**Lexicon Path:** `config/hindi_pronunciation_lexicon.json` (`version: 1.0.0`)  
**Private Audio Samples:** `reports/v3_stage02_hindi_quality/private_audio/word_tests/` (gitignored, 102 WAVs preserved for owner listening)

## 1. Methodology
- Tested all 17 owner-reported words in **3 natural Hindi sentence contexts each** (17 × 3 × 2 variants = 102 WAVs) using `IndicF5` (`nfe_step=8`, `seed=42`) followed by `IndicConformer` ASR validation.
- Compared original pronunciation against context-aware word separation, prosodic pauses, alternative Devanagari transliteration, and simple Hindi equivalents.
- **Important Limitation:** ASR similarity/pass rate measures *intelligibility to IndicConformer*, not human-judged naturalness or phoneme perfection. All 20 lexicon entries remain `human_approval_status: "PENDING"`.

## 2. Measured Results Across All 17 Words (3 Contexts Each)

| ID | Original Word | Candidate Spoken Form | Strategy | Orig ASR Pass / Avg Sim | Cand ASR Pass / Avg Sim | Verification Status & Notes |
|---|---|---|---|---|---|---|
| `w01` | `जनप्रतिनिधियों` | `जन प्रतिनिधियों` | Word separation | 3/3 (`1.000`) | 3/3 (`0.916`) | Both intelligible; ASR joins word, owner listening needed to pick preferred cadence. |
| `w02` | `नेल्लोर` | `नेल्लोर,` | Prosodic pause | 3/3 (`1.000`) | 3/3 (`1.000`) | Proper noun preserved in `display_hi`; pause in `tts_hi` only. |
| `w03` | `व्हिस्पर मॉडल्स` | `व्हिस्पर मॉडल` | Singular loanword | 3/3 (`0.904`) | 3/3 (`0.916`) | ASR hears `विस्पर`; `व्हिस्पर मॉडल` improves average similarity slightly. |
| `w04` | `डेवलपर` | `डेवलपर,` | Prosodic pause | 3/3 (`0.955`) | 3/3 (`0.978`) | **Unresolved partial risk:** ctx1 improved (`0.922 -> 1.0`), ctx2 still transcribed as `डेबल पर`. |
| `w05` | `कोम्मलापुडी` | `कोम्मलापुड़ी` | Alt transliteration + pause | 3/3 (`0.936`) | 3/3 (`0.938`) | **Unresolved partial risk:** ASR outputs `कोमलापुड़ी`/`कौमलापुड़ी`; `display_hi` keeps `कोम्मलापुडी`. |
| `w06` | `पुनर्स्थापना` | `फिर से बसाने` | Simple Hindi equivalent | 3/3 (`1.000`) | 3/3 (`1.000`) | `फिर से बसाने` preferred for conversational clarity. |
| `w07` | `पुनर्स्थापित` | `फिर से तैयार` | Simple Hindi equivalent | 3/3 (`1.000`) | 3/3 (`1.000`) | `फिर से तैयार` preferred for conversational clarity. |
| `w08` | `रेनफॉरेस्ट` | `वर्षावन` | Simple Hindi equivalent | 2/3 (`0.960`) | **3/3 (`0.985`)** | Clear ASR & naturalness gain (`रेनफॉरेस्ट` caused `सौंप लेते हैं` error in ctx2). |
| `w09` | `ड्रेनेज` | `जल निकासी` | Simple Hindi equivalent | 3/3 (`1.000`) | 3/3 (`1.000`) | Natural Hindi `जल निकासी` avoids awkward English loanword. |
| `w10` | `डेवलपमेंट अथॉरिटी` | `विकास प्राधिकरण` | Simple Hindi equivalent | 3/3 (`1.000`) | 3/3 (`1.000`) | Natural Hindi equivalent preserving region qualifier. |
| `w11` | `एयरफेयर` | `हवाई किराया` | Simple Hindi equivalent | 3/3 (`0.984`) | 3/3 (`0.984`) | Clear conversational Hindi. |
| `w12` | `लेटेंसी` | `कम समय में` | Simple Hindi equivalent | 2/3 (`0.963`) | **3/3 (`0.981`)** | `लेटेंसी` failed ctx2/had lower accuracy; `कम समय में` reached `3/3`. |
| `w13` | `प्रोडक्शन स्केल` | `बड़े पैमाने पर उपयोग` | Simple Hindi equivalent | 3/3 (`0.963`) | **3/3 (`0.983`)** | Avoids `सब्र` / `टीयर` artifacts. |
| `w14` | `ग्रोक` | `ग्रॉक` | Alt transliteration + pause | 3/3 (`0.900`) | 3/3 (`0.935`) | `ग्रोक` heard as `ग्रोप`; `ग्रॉक` reached `1.0` in ctx2 & ctx3. `display_hi` keeps `ग्रोक`. |
| `w15` | `ए आई एपीआई` | `एआई ए पी आई` | Spaced acronym | 3/3 (`0.904`) | 3/3 (`0.897`) | **Unresolved risk:** IndicF5/ASR still clips `ए आई एपीआई` (`आईएपीआई` / dropped in full-script replay). |
| `w16` | `आरपीएम` | `प्रति मिनट अनुरोध` | Simple Hindi equivalent | 3/3 (`1.000`) | 3/3 (`1.000`) | Replaces opaque acronym with plain Hindi meaning. |
| `w17` | `फ्री टियर` | `मुफ्त योजना` | Simple Hindi equivalent | 3/3 (`0.915`) | **3/3 (`0.981`)** | Significant clarity improvement over `फ्रीटियर`. |

## 3. Display vs Spoken Representation Separation
Implemented in `hindi_language_gate.build_script_representations()`:
- `factual_script`: Evidence-grounded source meaning.
- `display_hi`: Natural conversational Hindi (`वर्षावन`, `जल निकासी`, `हवाई किराया`, `मुफ्त योजना`) without phonetic respellings (`कोम्मलापुड़ी`, `ग्रॉक`, `ए पी आई`) or TTS-only commas.
- `narration_hi`: Complete, grammatically validated Hindi narration.
- `tts_hi`: Pronunciation-optimized spoken text using context-restricted rules (`_DEV_BOUNDARY_L` + `_DEV_BOUNDARY_R` + `required_context_regex`).
- `captions_hi`: Clean audio-aligned Hindi captions matching `display_hi`.
