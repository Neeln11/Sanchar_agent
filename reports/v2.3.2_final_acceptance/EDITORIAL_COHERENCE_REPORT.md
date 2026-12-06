# V2.3.2 Editorial Coherence Report

- **Single-Story Default**: Slots 1–3 (`INTL_TOP5`, `INDIA_TOP5_1`, `INDIA_TOP5_2`) now select `count=1` verified story per Short, preserving existing slot IDs.
- **Cohesive 4-Beat Script**: `generate_coherent_hindi_script()` in [`content_brain.py`](file:///d:/GTA%206/content_brain.py) generates 4 distinct beats (Specific Hook → Core Fact + Source Attribution → Background/Explanation → Why It Matters / Takeaway) with synced scene headings.
- **Generic Hooks & Sensitive CTAs**: Removed `"क्या आपने ये अपडेट देखा?"` / `"Aaj ki badi khabar"` / `"Kya aapko pata hai?"`; sensitive stories suppress forced comment CTAs.
- **Pronunciation Dictionary**: Added `PRONUNCIATION_DICT` (`Groq`→`ग्रोक`, `Llama`→`लामा`, `Hugging Face`→`हगिंग फेस`, `RBI`→`आरबीआई`, `IPO`→`आईपीओ`, `bps`→`बेसिस पॉइंट`).
- **Result**: All 4 episodes passed every LLM editorial, factual, storytelling, and hook gate on Attempt 1/3 in the latest strict local dry run.
