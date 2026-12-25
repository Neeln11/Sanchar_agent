# Stage 1.1.1 — Factual False-Acceptance Root-Cause Analysis

## Why These Defects Escaped Prior Gates
1. **No impossible-chronology check:** LLM hallucinated `"सौ पच्चीस अरब वर्ष पूर्व"` (125B yrs > 13.8B yr universe age) in `orig_replay_sparks`; no numeric range guard existed for cosmic/geological timelines.
2. **No sensory-modality substitution check:** LLM translated `"sulfur signature"` as `"अजीब गंध मिली"` (smell) in `s111_auto_a2`; prior claim validators checked missing values/units, not chemical-vs-olfactory drift.
3. **Narrow uncertainty regex:** Prior check missed `"पक्के सबूत"`, `"पूरी तरह सक्षम"`, and `"may "` (with trailing space vs `"may have"`).
4. **No conditional-survival ease check:** `"आसानी से जीवित"` bypassed `"could survive ... if properly shielded"`.
5. **No study-population generalization check:** `"दुनिया भर के सभी लोगों"` bypassed `"participants"`.

## Generalized Guards Added (`hindi_language_gate.py`)
- `IMPOSSIBLE_CHRONOLOGY_OVER_UNIVERSE_AGE`
- `CHEMICAL_SIGNATURE_AS_SMELL_HALLUCINATION`
- `CONDITIONAL_SURVIVAL_OVERSTATED`
- `STUDY_POPULATION_OVERGENERALIZED`
- Expanded `UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM` (`पक्के सबूत`, `पूरी तरह सक्षम`, `may `)

## Verification
- `run_stage111_factual_tests.py`: **`12/12` PASSED**
- All 10 regression suites: **`79/79` PASSED** (including `run_stage021_hardening_tests.py` confirming `पेड` ≠ `पेड़` preserved!)
- `TARGETED_HELD_OUT_CHALLENGE_RESULTS.json`: **`10/10` defective rejected (`0` false accepts)**, `9/10` valid passed (`90.0%`), `nukta_tez_similarity=1.0`.
