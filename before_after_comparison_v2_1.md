# Before / After Comparison — V1 vs V2 vs V2.1 (`v2-editorial-upgrade`)

| Dimension | V1 (Legacy) | V2 (Initial Upgrade) | V2.1 (Critical Corrections) |
|---|---|---|---|
| **Quality Gate (`quality_gate.py`)** | None / basic file check | Key-existence checks awarding hardcoded `100/100` on all 4 slots | 5-pillar evidence-based evaluation (`94/100` to `98/100`); marks unavailable LLM review as `NOT_EVALUATED`; 6-timestamp OpenCV black/frozen frame checks; strict critical blockers |
| **Incomplete Sentences** | Raw RSS titles truncated mid-word | `"that should"`, `"restores"`, `"as India Inc"` passed gate | `rewrite_complete_headline()` + `is_incomplete_sentence()` reject dangling endings, ellipses, and generic liveblog stubs before rendering |
| **English SRT Captions** | Long whole-story blocks | Single cues up to `19s` long | `3-6` words per cue, `<= 4.0s` duration, max 2 lines wrapped to `840px` (`F["h2"]`), `0` overlaps, `0` overflows (`28`, `22`, `30`, `12` cues across Slots 1–4) |
| **Article Context & Script** | Translated RSS headlines | Raw RSS `<p>` scrape risked boilerplate & mid-clause cuts | Strips `<figure>`, `<figcaption>`, `<time>`, paywall/byline boilerplate; extracts complete sentences; 5-hook evaluation & selection |
| **Claim Verification** | None | `source_urls` list only | `claim_verification.json` with claim text, source URL, source name, `pub_timestamp`, `verified_at`, supporting evidence, `VERIFIED`/`CORROBORATED` status, and numerical values |
| **Visual Bugs** | Static / cluttered | `CROSSFADE` black frame at `t=0.0s`; `KEY_WORD_HIGHLIGHT` yellow pill text overflow | `black_frames: 0` across all 4 MP4s; `KEY_WORD_HIGHLIGHT` widened to `800px` and word-fitted via `fit_text_lines` |
| **Negative Test Suite** | None | None | `run_negative_tests.py`: **16/16** defective cases rejected (`0` false passes) |
