# Stage 1.1 — Fresh Autonomous Episodes Report

Live autonomous execution ran through `autonomous_discovery.py` + `run_stage11_autonomous_four.py` (ScienceDaily RSS feeds -> 100-pt ranking -> originality filter -> free-tier Groq/Gemini LLM -> Stage 1.1 gates -> IndicF5 -> `1080×1920` MP4 -> dynamic critical-term acoustic gate).

| Episode ID | Pillar | Duration | Acoustic Verdict | Sim | Gate Findings (Honest Reporting) |
|---|---|---|---|---|---|
| `auto_a1_science` | `amazing_facts_science` | `52.44s` (`OK`) | **FAILED** | `0.962` | `U+2011` hyphen bug on `कार्बन‑आधारित`/`छोटे‑छोटे` (now fixed in `acoustic_validator.py`) + genuine TTS/ASR shift `प्रवाह -> प्रभाव`. |
| `auto_a2_science` | `amazing_facts_science` | `56.04s` (`OK`) | **FAILED** | `0.973` | Genuine TTS garbling on rare scientific terms: `टार्डिग्रेड्स -> टार्डिगेट`, `पराबैंगनी विकिरण -> परिरण`. |
| `auto_b1_psych` | `psychology_mysteries` | `58.50s` (`OK`) | **FAILED** | `0.918` | Genuine TTS garbling of digit string `146,000 वर्ष` (`हर्ष सर्ष पत्थर पक्की`). Prompt now forbids raw digits like `146,000`. |
| `auto_b2_psych` | `psychology_mysteries` | — | **BLOCKED** | — | Free-tier LLM rate limits (Gemini `429` / Groq `404` on deprecated `llama-3.3-70b-versatile`) exhausted eligible Pillar B RSS candidates under strict `title_coverage` & `REPEATED_4GRAM` gates. |

**Key Takeaway:** The hardened Stage 1.1 gates performed exactly as intended—blocking real TTS garbling on unseen LLM-generated scientific topics rather than allowing defective narration to pass.
