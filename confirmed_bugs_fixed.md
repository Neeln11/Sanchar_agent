# Confirmed Bugs Fixed in V2.1 (`v2-editorial-upgrade`)

## 1. Rubber-Stamped 100/100 Quality Gate (`quality_gate.py`)
- **Confirmed Bug (V2):** `quality_gate.py` checked only whether keys existed (`phrases`, `source_urls`, `scenes`, `hook`, `technical.ok`) and hardcoded `20/20` for factual, hook, and layout categories, causing incomplete sentences and 19-second captions to score `100/100`.
- **Root Cause:** No sentence-completeness detector, no `.srt` cue parser/width/duration checker, no frame sampling, and no claim-level verification check.
- **V2.1 Fix:** Replaced with a 5-pillar evidence-based gate (`deterministic_technical`, `factual_verification`, `semantic_content_hook`, `visual_layout`, `audio_and_captions`), explicit `NOT_EVALUATED` marking when LLM API keys are absent, 6-timestamp OpenCV black/frozen frame checks, and strict critical failure blockers.

## 2. Incomplete Sentences (`"that should"`, `"restores"`, `"as India Inc"`)
- **Confirmed Bug (V2):** `smart_trim(title, 55)` / `[:78]` character slicing cut headlines mid-clause (e.g., `"Astronomers discover a triple-star system that should"`).
- **Root Cause:** Arbitrary character slicing in `content_brain.py` (`smart_trim`) and `daily_orchestrator.py` without checking grammatical completeness.
- **V2.1 Fix:** Added `rewrite_complete_headline()` (clause-boundary / LLM-assisted rewriting) and `is_incomplete_sentence()` in `quality_gate.py` to reject trailing dangling words (`that`, `as`, `to`, `should`, `restores`, `inc`, etc.), ellipsis (`...`), and single-letter cutoffs before rendering.

## 3. Excessively Long & Overflowing English SRT Captions
- **Confirmed Bug (V2):** Single SRT cues lasted up to `19s` (e.g., entire stories in one cue), and multi-line SRT cues had line-width measurement bugs (`parse_srt_file()` joined lines with `" "` before `.splitlines()`).
- **Root Cause:** `auto_news_engine.py` did not split long cues under `4.0s` or wrap `.srt` text using the exact rendered font width (`840px` in `F["h2"]`), and `quality_gate.py` destroyed `\n` breaks when parsing `.srt`.
- **V2.1 Fix:** `make_caption_chunks()` + `generate_hindi_voice_and_english_subs()` split cues into `3-6` word semantic chunks (`<= 4.0s` per cue, max 2 lines wrapped via `fit_text_lines(..., 840, F["h2"])`), and `parse_srt_file()` preserves `\n` line breaks.

## 4. `CROSSFADE` Black Frame at `t = 0.0s` (`auto_news_engine.py`)
- **Confirmed Bug (V2.1 intermediate test):** `CROSSFADE` transition blended from an uninitialized black `base_bg` when `active == 0` at `t = 0.0s`, triggering `black_frames: 1` in OpenCV frame sampling.
- **Root Cause:** `if 0.0 <= dt < 0.42` executed even when `prev_frame_bgr is None`.
- **V2.1 Fix:** Guarded with `if 0.0 <= dt < 0.42 and prev_frame_bgr is not None:`. Verified `black_frames: 0` across all 4 videos.

## 5. Scraped HTML Boilerplate & Glued Tokens in `fetch_article_context()`
- **Confirmed Bug (V2.1 intermediate test):** Raw `<p>` extraction scraped BBC `<figcaption>` / `<time>` blocks (`"Image source, Getty ImagesByNadine..."`) and The Hindu / Economic Times paywall text (`"Account subscription benefits..."`, `"on the Report button."`), producing glued tokens and non-editorial captions.
- **Root Cause:** `re.sub(r"<[^>]+>", "", p)` stripped tags without inserting spaces, and `<figure>`/`<figcaption>`/`<time>` and paywall markers were not filtered.
- **V2.1 Fix:** Stripped `<figure>`, `<figcaption>`, `<time>`, replaced tags with spaces, filtered paywall/byline/copyright markers, and extracted complete sentences rather than arbitrary character slices.

## 6. `KEY_WORD_HIGHLIGHT` Yellow Pill Text Overflow (`auto_news_engine.py`)
- **Confirmed Bug (V2.1 contact-sheet inspection):** In Video 2 (`10s-20s`), `"STARLINK CLAIMS SECURI"` overflowed the `720px` yellow pill and truncated mid-word at `[:22]`.
- **Root Cause:** Fixed `720px` pill and `[:22]` character slice without measuring `F["h2"]` text width.
- **V2.1 Fix:** Widened pill to `800px` and fitted text cleanly on a word boundary using `fit_text_lines(..., 740, hl_font, max_lines=1)` with `F["h2"]`/`F["h3"]` fallback.
