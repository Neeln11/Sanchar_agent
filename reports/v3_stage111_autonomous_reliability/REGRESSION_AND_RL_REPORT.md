# Stage 1.1.1 — Scientific Pronunciation, RL Uncertainty & Regression Report

## 1. Scientific Pronunciation Lexicon (`config/hindi_pronunciation_lexicon.json`)
Added 5 context-restricted entries (all marked `human_approval_status: "PENDING"`):
- `lex_022_pravah`: `प्रवाह` -> `बहाव` (water/air/flow context only)
- `lex_023_tardigrades`: `टार्डिग्रेड्स` -> `वॉटर बियर`
- `lex_024_ultraviolet`: `पराबैंगनी विकिरण` -> `पराबैंगनी, विकिरण`
- `lex_025_kshitij`: `क्षितिज` -> `क्षितिज,`
- `lex_026_sushupt_avastha`: `सुषुप्त अवस्था` -> `गहरी नींद जैसी अवस्था`

## 2. RL Uncertainty Fix (`reward_engine.py`)
- Binomial Wald CI is now computed **strictly** for bounded Bernoulli rate metrics (`engaged_views_rate` in `[0, 1]`), NOT for continuous composite rewards, average view percentage (`>100%` possible), or subscriber counts.
- Composite rewards report explicit `sample_confidence_tier` (`NO_VIEWS`, `LOW_SAMPLE`, `MODERATE_SAMPLE`, `ADEQUATE_SAMPLE`).
- Learning mode remains `SHADOW_MODE`.

## 3. Regression Test Results (`49/49` PASSED)
- `run_stage111_tests.py`: `7/7` PASS
- `run_stage11_tests.py`: `5/5` PASS
- `run_stage1_tests.py`: `7/7` PASS
- `run_stage021_hardening_tests.py`: `5/5` PASS
- `run_stage02_hindi_quality_tests.py`: `6/6` PASS
- `run_stage01_reliability_tests.py`: `5/5` PASS
- `run_stage0_foundation_tests.py`: `7/7` PASS
- `run_v2342_acceptance_tests.py`: `7/7` PASS
