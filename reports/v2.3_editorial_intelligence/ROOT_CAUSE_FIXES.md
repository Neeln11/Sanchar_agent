# Root Cause Fixes — December 5 Defects Resolved in V2.3

1. **ET Promo Widgets Marked `VERIFIED` (`"Looking for the best mutual funds to invest?"`, `"Is low cost still a strength?"`):**
   - *Root Cause:* `fetch_article_context()` scanned page-wide `<p>` tags without `<article>` scoping or promo filters, and `claim_verifications` never checked claim-to-evidence overlap.
   - *Fix:* `extract_article_evidence()` prioritizes JSON-LD and `<article>`/`<main>` containers, filters `BAD_EVIDENCE_MARKERS`, and `verify_claim_against_evidence()` marks low-overlap or promo text `UNSUPPORTED`.
2. **Mid-Word YouTube Title Truncation (`investor w`, `if it ‘a`, `Long-Short F`):**
   - *Root Cause:* `daily_orchestrator.py` used `title[:68]` raw character slicing.
   - *Fix:* `build_clean_yt_title()` + `quality_gate.py` `is_incomplete_sentence()` enforce word-boundary completeness and curly-quote cutoff rejection.
3. **Wrong `defaultAudioLanguage: "bn"` (Bengali):**
   - *Root Cause:* `youtube_uploader.py` omitted `defaultAudioLanguage` in `videos().insert()`.
   - *Fix:* Explicitly sets `defaultAudioLanguage="hi"`, `defaultLanguage="en"`, verifies via `videos().list` read-back, and `quality_gate.py` rejects non-`"hi"` specs.
4. **Misleading `99%` Ring Chart Above `110.66%` (`thumb_i_W3xot6sbY.jpg`):**
   - *Root Cause:* `DONUT_STAT`/`RING_GAUGE` clamped percentage arcs without checking bounds.
   - *Fix:* `pick_semantic_scene()` routes `>100%` / `<0%` to `METRIC_CARD`; `auto_news_engine.py` refuses to clamp out-of-bounds gauges; `quality_gate.py` hard-fails `RING_GAUGE` outside `0..100%`.
5. **Arbitrary `Q:` / `A:` Splits (`thumb_m_05DOGgB2A.jpg`, `thumb_uSGK5CVWlPI.jpg`):**
   - *Root Cause:* Headlines were split mid-clause into `Q:` and `A:` fields.
   - *Fix:* Replaced with `EDITORIAL_CARD` and `WHY_IT_MATTERS` scenes; `quality_gate.py` hard-fails `FAQ_QA` unless `q` ends with `?` and `a` is a complete answer.
6. **Repeated `NotebookLM` & `"just 28"` Story Across Dec 4–5:**
   - *Root Cause:* `select_verified_ai_tool()` fell back to tool #0 and no persistent `content_history.json` tracked AI tool cooldowns.
   - *Fix:* `content_history.json` enforces 7-day story deduplication and 30-day AI tool cooldown (returns `None` if exhausted).
7. **YouTube Analytics API `403 accessNotConfigured`:**
   - *Verified:* `youtubeanalytics.googleapis.com` is now enabled in GCP project `864140688004` and `analytics_tracker.py --fetch-api` returns `AVAILABLE` with real video metrics.
