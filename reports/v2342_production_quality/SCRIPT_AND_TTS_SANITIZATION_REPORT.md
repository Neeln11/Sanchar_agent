# Script & TTS Sanitization Report (V2.3.4.2)

## 1. `sanitize_tts_hindi()` (`content_brain.py`)
Prepares `phrases[i]["tts_hi"]` for clean Hindi IndicF5 synthesis:
- Strips `(स्रोत: ...)`, `https?://\S+`, mixed Devanagari/ASCII domain fragments (e.g., `हगिंग फेस.co/spaces`), ellipses (`…`, `...`), raw ASCII parentheticals (`(depends only on your PC RAM/GPU)`), and dangling `(`.
- Transliterates Hinglish/tech terms (`_TECH_TRANSLIT_MAP`: `AI`, `API`, `CLI`, `GPU`, `CPU`, `RAM`, `LLM`, `ZeroGPU`, `Hugging Face`, `NotebookLM`, `Free tier`, `Cloud`, `Wego`, `Ollama`, `Llama`, `DeepSeek`, etc.) and all-caps 2–5 letter ASCII acronyms (`[A-Z]{2,5}`, e.g., `JSW` -> `जे एस डब्ल्यू`, `MG` -> `एम जी`) into Devanagari letter pronunciations.
- Normalizes Hindi spelling/punctuation glitches (`अभारी -> आभारी`, `!। -> !`, `।। -> ।`) and inserts prosodic comma pauses before standalone tens followed by units (`चालीस प्रतिशत`, etc.) to prevent compound slurring.

## 2. Pre-TTS Script & Unit Fixes
- **Devanagari Enforcement (`_validate_script_json`):** Rejects Romanized Hindi beats (`< 45%` Devanagari letters) before TTS, and strips `(स्रोत: ...)` / `https?://\S+` from LLM repair outputs instead of aborting repair.
- **Numerical Unit Word Boundaries (`hindi_numbers.py`):** Added `\b` boundaries to ASCII unit abbreviations (`rs\.?`, `km`, `bps`, `cr`) in `UNIT_PATTERNS` so words like `passengers` or `years` never false-match `INR`.
- **Decimal + Scale Parsing (`hindi_numbers.py`):** Scaled decimal phrases like `एक दशमलव सात मिलियन` (`1.7 मिलियन`) properly compute `1700000` (`COUNT`).
- **Quality Gate Alignment (`quality_gate.py`):** Passes `tts_hi` (the actual spoken Devanagari script) rather than raw `hi` to `validate_rendered_audio()`.
