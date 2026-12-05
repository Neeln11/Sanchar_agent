# Regression Test Report — V2.3 (`run_v23_regression_tests.py` & `run_negative_tests.py`)

## 1. V2.3 Regression Suite (`v23_regression_results.json`) — **15/15 Passed**
| # | Test Case | Expected | Actual | Status |
|---:|---|---|---|---|
| 1 | `01_promo_text_rejection` (`"Looking for the best mutual funds..."`) | Reject | `UNSUPPORTED` + Gate `False` | **PASS** |
| 2 | `02_unsupported_claim_rejection` | Reject | Gate `False` | **PASS** |
| 3 | `03_claim_evidence_entailment` | Accept `SUPPORTS` | `VERIFIED` | **PASS** |
| 4 | `04_canonical_url_tracking_strip` | Strip `at_medium`/`utm_*` | Clean URL | **PASS** |
| 5 | `05_incomplete_headline_rejection` (`investor w`, `if it ‘a`, `Long-Short F`, `just 28`, `We wont be there`) | Reject all 5 | All 5 rejected | **PASS** |
| 6 | `06_word_boundary_title_generation` | Complete `<=95` chars | Clean `#Shorts` title | **PASS** |
| 7 | `07_numerical_consistency` (`420%` vs `759%` evidence) | `MISMATCH` | `MISMATCH` | **PASS** |
| 8 | `08_percentage_bounds_and_gt100_metric_card` (`0,50,99,100,110.66,759.07,-12.5`) | `METRIC_CARD` for `>100/<0`, `RING_GAUGE` for `0..100` | Verified | **PASS** |
| 9 | `09_arbitrary_qa_split_rejected` | Reject | Gate `False` | **PASS** |
| 10 | `10_long_word_overflow_rejected` | Reject | Gate `False` | **PASS** |
| 11 | `11_audio_language_bn_rejected` | Reject | Gate `False` | **PASS** |
| 12 | `12_subtitle_sync_valid` | All cues `<=5.5s` | Verified | **PASS** |
| 13 | `13_semantic_duplicate_and_30d_ai_cooldown` | Dup=`True`, Tool=`None` | Verified | **PASS** |
| 14 | `14_reconciliation_schedule_late_and_dup_block` | Reconcile + `11:30Z` + Late | Verified | **PASS** |
| 15 | `15_analytics_explicit_auth_status` | `AUTH_REQUIRED` | `AUTH_REQUIRED` | **PASS** |

## 2. Negative Quality Gate Suite (`negative_test_results.json`) — **16/16 Passed**
All 16 defective cases (`01_incomplete_headline` through `16_duplicate_upload_attempt`, including `640x480`, missing audio, `black_frames: 6`, `frozen: True`, and clipped audio) were rejected (`0` false passes).
