# Stage 0.2.1 — Four-Episode Final Replay Report

**Branch:** `v2.3-editorial-intelligence`  
**Frozen Candidate Commit:** `35d45dd372199117569f1f46863f5fcbde91e597`  
**Local Previews (gitignored):** `reports/v3_stage021_final_hindi_quality/private_videos/` & `private_audio/`

## Summary of All 4 Hardened Episodes

| Episode | Evidence Qualifiers Preserved | Post-Transform Boundaries & Idempotency | Acoustic Verdict | Similarity | WER | Critical Term Failures |
|---|---|---|---|---|---|---|
| `01_INTL_TOP5` (Britain Rainforests) | `चालीस प्रतिशत तक` (`up to 40%`), `घट सकता है` (`could reduce`) | `5/5 PASSED`, `idempotent=True` | **PASSED** | `0.977` | `0.036` | `[]` |
| `02_INDIA_TOP5_1` (Nellore Drainage) | `बत्तीस लाख रुपये` (`₹32 lakh`), `अनुमानित लागत`, `नींव रखी गई`; unverified `42`/`80 lakh` removed; `36 lakh` root-caused as mistranslation/hallucination | `5/5 PASSED`, `idempotent=True` | **PASSED** | `0.935` | `0.107` | `[]` |
| `03_INDIA_TOP5_2` (Flight Airfares) | `औसत हवाई किराया` (`average`), `छप्पन प्रतिशत` (`56%`), removed unsupported `लगभग सभी एयरलाइनों` & `बढ़ती मांग के कारण` | `5/5 PASSED`, `idempotent=True` | **PASSED** | `0.965` | `0.052` | `[]` |
| `04_FREE_AI_TOOL` (Groq Cloud) | Separated `एआई` and `एपीआई` across sentences, `भुगतान वाली योजना`, `मुफ्त डेवलपर खाता`, daily token & RPM caps preserved | `5/5 PASSED`, `idempotent=True` | **PASSED** | `0.961` | `0.062` | `[]` |

All 4 episodes were synthesized with IndicF5 (`nfe_step=8`), segment-validated with bounded recovery, rendered into local MP4s, and validated with `acoustic_validator.validate_rendered_audio()`.
