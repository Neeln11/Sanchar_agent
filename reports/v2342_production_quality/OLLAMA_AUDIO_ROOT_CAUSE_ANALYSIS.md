# Ollama Short (`9ZGuInMyHOs`) Audio Root-Cause Analysis (Phase 1)

**Artifact Inspected:** `DAILY_20261210_04_FREE_AI_TOOL.mp4` (`23.42s`, Run `48578083013`)

## 1. Ground-Truth Script vs IndicConformer ASR Transcripts
- **Seg 0 (`0.00–5.37s`) Script:** `"बिना इंटरनेट और बिना किसी मासिक फीस के आप अपने लैपटॉप पर खुद का एआई चला सकते हैं!"`
  - **IndicConformer RNNT:** `"बिना इंटरनेट और बिना किसी मासिक फीस के आप अपने लैपटॉप पर खुद का या ही चला सकते हैं"`
  - **Root Cause:** `"बिना"` WAS synthesized in the MP4 (`0.0s`). The owner's perceived missing `"बिना"` at the start and `"बिना इंटरनेट और बिना किसी"` at the end were caused by **YouTube Shorts seamless auto-looping** (MP4 ends abruptly at `23.42s` right after `"आजमाएंगे"` and loops to `0.0s`). Meanwhile, `"एआई"` was pronounced poorly and heard as `"या ही"`.
- **Seg 1 (`5.79–13.03s`) Script:** `"ollama.com से इसे इंस्टॉल करें और एक कमांड में लामा या डीपसीक मॉडल्स पूरी प्राइवेसी के साथ ऑफलाइन चलाएं।"`
  - **IndicConformer RNNT:** `"ओलामा डॉट कॉम से इसे इंस्टॉल करें और एक कमांड में लामा या डीपसिक मॉल्ट पूरी प्राइवेसी के साथ ऑफलाइन चलाएं"`
  - **Root Cause:** Raw domain `"ollama.com"` caused TTS to speak `"ओलामा डॉट कॉम"`, and `"मॉडल्स"` slurred into `"मॉल्ट"`.
- **Seg 2 (`13.37–20.22s`) Script:** `"फ्री प्लान में शामिल है, Unlimited local usage (depends only on your PC RAM/GPU)। और इसके लिए No account required for local CLI की जरूरत होती है।"`
  - **IndicConformer RNNT:** **`""` (EMPTY STRING!)** (and full-audio RNNT skipped almost the entire sentence: `"प्लान में शामिल है जरूरत होती है"`).
  - **IndicConformer CTC:** `"लान न रग लोहा की जरूरत होती है"` (matching the owner's heard gibberish `"नाम ज्ञान रघड़खंड लोहांसोई की जरूरत होती है"` + `"NVIDIA GeForce GPU"`).
  - **Root Cause:** Raw ASCII multi-word English strings (`"Unlimited local usage (depends only on your PC RAM/GPU)"`, `"No account required for local CLI"`) were fed directly to Hindi IndicF5, producing unintelligible phonetic gibberish. The V2.3.4 Quality Gate passed it (`95/100`) because `numerical_manifest` was empty and `acoustic_validator.py` did not check segment-level WER/CER or empty segment transcripts!
- **Seg 3 (`20.56–23.42s`) Script:** `"क्या आप इस एआई टूल को अपने वर्कफ़्लो में आज़माएंगे?"`
  - **IndicConformer RNNT:** `"क्या आप इस ए टूल को अपने वर्कफ्लो में आजमाएंगे"`
  - **Root Cause:** `"एआई"` slurred into `"ए"`, and zero trailing silence padding caused YouTube Shorts to loop immediately into `"बिना इंटरनेट..."`.
