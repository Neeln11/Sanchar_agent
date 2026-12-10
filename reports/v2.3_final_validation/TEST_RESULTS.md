# Test Results — V2.3 Independent Pre-Merge Validation

| Suite | Command | Total | Passed | Failed | Skipped | Duration |
|---|---|---:|---:|---:|---:|---:|
| **V2.3 Regression Suite** | `python run_v23_regression_tests.py` | 15 | **15** | 0 | 0 | **18.67s** |
| **Negative Quality Gate Suite** | `python run_negative_tests.py` | 16 | **16** | 0 | 0 | **46.98s** |
| **Total** | — | **31** | **31** | **0** | **0** | **65.65s** |

## December 5 Defect Regression Coverage (All Verified Blocked)
1. **Truncated headlines** (`investor w`, `if it ‘a`, `Long-Short F`, `just 28`, `We wont be there`): **Blocked** (`05_incomplete_headline_rejection`).
2. **Unrelated promotional evidence** (`"Looking for the best mutual funds..."`, `"Is low cost still a strength?"`): **Blocked** (`01_promo_text_rejection` -> `UNSUPPORTED`).
3. **Unsupported factual claims**: **Blocked** (`02_unsupported_claim_rejection`, `03_missing_source`).
4. **Incorrect Bengali (`bn`) audio metadata**: **Blocked** (`11_audio_language_bn_rejected`).
5. **Fake Q&A scenes** (`Q: Scientists discover fish` / `A: from the 1800s`): **Blocked** (`09_arbitrary_qa_split_rejected`).
6. **Incorrect percentage gauges** (`110.66%`, `759.07%`, `-12.5%` in `RING_GAUGE` rejected; routed to `METRIC_CARD`; `0, 50, 99, 100` valid in `RING_GAUGE`): **Verified** (`08_percentage_bounds_and_gt100_metric_card`).
7. **Clipped / overflowing visual text**: **Blocked** (`10_long_word_overflow_rejected`, `07_caption_overflow`).
8. **Repeated AI tools** (30-day cooldown, returns `None` when exhausted): **Verified** (`13_semantic_duplicate_and_30d_ai_cooldown`).
9. **Duplicate news stories**: **Blocked** (`13_semantic_duplicate_and_30d_ai_cooldown`, `05_duplicate_story`).
10. **Duplicate video uploads & reconciliation**: **Blocked** (`14_reconciliation_schedule_late_and_dup_block`, `16_duplicate_upload_attempt`).
