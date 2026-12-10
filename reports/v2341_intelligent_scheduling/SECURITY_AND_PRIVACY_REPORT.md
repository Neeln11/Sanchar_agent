# Security & Privacy Report (Phases 12 & 14)

- **Reference Voice Privacy:** Owner reference voice remains chunked across 6 GitHub Secrets (`TFE_REFERENCE_VOICE_B64_01..06`), reconstructed only into `/tmp/tfe_ref_voice.wav`, SHA-256 verified (`e1bf7a4e58fc86b3fe2ef6150c049543aa48bcaee9f31a3ac71f94dec4f003be`), and removed `if: always()` (`REF_VOICE_CLEANUP_VERIFIED_ABSENT`). Never committed to Git or uploaded in artifacts.
- **Credentials & Tokens:** `HF_TOKEN`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `YOUTUBE_CLIENT_SECRETS_JSON`, and `YOUTUBE_TOKEN_JSON` are never printed in logs or reports.
- **Quality Gates Unchanged:** All V2.3.4 factual, numerical, acoustic (IndicConformer RNNT+CTC), copyright, and commercial voice checks remain strictly enforced.
- **Production Safety:** `main` branch untouched (`248025719e10`), live `cron-job.org` untouched, zero public uploads during testing.
