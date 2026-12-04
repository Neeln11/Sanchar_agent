# Production Readiness Checklist — The Fact Engine V2.1

- **Git Branch Status:** All V2.1 fixes live on `v2-editorial-upgrade` (`main` untouched pending your approval).
- **Quality Gate (`quality_gate.py`):** 5-pillar evidence-based evaluation active (`deterministic_technical`, `factual_verification`, `semantic_content_hook`, `visual_layout`, `audio_and_captions`). Critical checks block publishing on failure (`0` false passes across **16/16** negative tests in `negative_test_results.json`).
- **Optional LLM Semantic Review:** Currently `NOT_EVALUATED` locally because `GEMINI_API_KEY` / `GROQ_API_KEY` are not set in the local environment; deterministic sentence, hook, caption, claim-verification, and OpenCV/FFmpeg checks are all active and passing (`94–98/100`). Set `GEMINI_API_KEY` or `GROQ_API_KEY` in GitHub Secrets to enable live LLM editorial polish & semantic scoring.
- **Visual & Caption Integrity:** Verified via 4 generated MP4s, 4 `.srt` files, and visual inspection of `contact_sheet_1..4.jpg` (`0` black frames, `0` frozen videos, `0` SRT overlaps/overflows, `<= 4.0s` cue durations).
- **Recommended Next Step Before Merging to `main`:**
  1. Trigger `.github/workflows/daily_fact_engine.yml` on branch `v2-editorial-upgrade` with `dry_run = true` in GitHub Actions UI to verify `ubuntu-latest` font/FFmpeg/upload-prep execution.
  2. Review the 4 V2.1 MP4s, SRTs, and `claim_verification.json`, then approve merging `v2-editorial-upgrade` into `main`.
