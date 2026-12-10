# Final Migration Preflight (Phase 1)

- **Development Candidate:** `1525b85` on `v2.3-editorial-intelligence` (code `86f3281` + pre-gen reservation persistence, private analytics cache, `CLIENT_SECRETS_JSON` fix, and `dispatcher.py`).
- **Prior `origin/main` SHA:** `be618dee05a7b02bc17d4a991a401bd5f45c7ce9` (including automated bot commits through `2026-12-09`).
- **Backup Tag Created:** `backup-main-pre-v2341-be618de` (pushed to `origin`).
- **GitHub Secrets Verified:** All 13 required secrets present (`CLIENT_SECRETS_JSON`, `YOUTUBE_TOKEN_JSON`, `HF_TOKEN`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `TFE_REFERENCE_VOICE_B64_01..06`, `TFE_REFERENCE_VOICE_TEXT`, `TFE_REFERENCE_VOICE_LICENSED`).
- **Zero Active Production Runs / Scheduled Videos:** Verified via GitHub Actions API and YouTube Data API before merge.
