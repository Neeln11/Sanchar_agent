# Stage 1.1.1 — Title Coverage Semantic Audit

## Audit Findings on `_TITLE_STOP_WORDS`
Previously added words that can carry **material condition, negation, temporal, comparison, or scope meaning** were **removed** from `_TITLE_STOP_WORDS` in `hindi_language_gate.py`:
- **Negation / condition:** `बिना`
- **Comparison:** `अधिक`
- **Temporal:** `पहले`, `साल`
- **Scope / quantifiers:** `सब`, `कोई`, `कुछ`
- **Truth claim:** `सच`

## Retained Pure Grammatical Function Words & Verb Inflections
- Pure inflections added to fix `fv04`/`fv19` false rejections: `लगता`, `लगती`, `लगते`, `देखता`, `देखती`, `देखते` (alongside existing `आते`, `जाता`, `दिखता`, `करता`, etc.).

## Adversarial Negation Check
- `check_title_question_coverage()` now explicitly checks negation polarity (`बिना`, `नहीं`, `मत`) and returns `material_flags: ["MISSING_TITLE_NEGATION"]` when a title asks a negated condition that the narration drops.
- Verified by `test_11_adversarial_stopword_negation_preserved` in `run_stage111_revision_tests.py`.
