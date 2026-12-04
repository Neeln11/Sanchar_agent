# Before vs After Comparison (V1 vs V2)

| Dimension | V1 (`main` @ `91da438`) | V2 (`v2-editorial-upgrade`) |
|---|---|---|
| **Story Selection** | Keyword count only; could pick >72h stories or same event across feeds | 7-factor weighted editorial score (`Importance 20%`, `Relevance 20%`, `Curiosity 15%`, `Freshness 15%`, `Reliability 15%`, `Visual 10%`, `Originality 5%`), `<24h` preference, semantic fingerprint dedupe |
| **Free AI Tool Verification** | Parsed unverified RSS titles (e.g. `"JELLYFISH ALTERNATIVES A"`) and claimed `RS 0 FREE` | `VERIFIED_AI_TOOLS` + live HTTP URL check, explicit free-tier limits, account requirements, open-source flag, and verification date (`2026-12-04`) |
| **Visual Identity** | 25 random themes + 20 random transitions + floating dots overlapping text | 4 consistent signature identities (`SIG_INTL_NAVY`, `SIG_INDIA_SAFFRON`, `SIG_BIZ_EMERALD`, `SIG_AI_INDIGO`), zero clutter, safe-zone aligned |
| **Text & Captions** | Hard character slicing (`[:18]`, `[:24]`) + fake word-level English timing over Hindi audio | `fit_text_lines()` bounding-box measurement + semantic 3–7 word phrase-level English caption segments + `.srt` export |
| **Audio & Mixing** | 96 kHz upsampled AAC, fixed `volume=0.18` BGM, fixed `0.38s` pauses | 48 kHz AAC, `sidechaincompress` dynamic ducking, smooth BGM fades, `pronunciation.py` dictionary + punctuation-aware pauses |
| **Pre-Upload Quality Control** | None (silent upload failures possible) | Mandatory `quality_gate.py` (`>=85/100`), blocks missing sources/clipping/black frames, up to 3x auto-retry, `upload_state.json` |
