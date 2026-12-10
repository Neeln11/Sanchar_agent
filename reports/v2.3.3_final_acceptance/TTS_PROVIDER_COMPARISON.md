# V2.3.3 TTS Provider Comparison

| Engine | Hindi & Hinglish Quality | Large Numbers (Verbalized) | Avg Segment Latency | GitHub Actions Linux Compat | Cost / Licensing | Verdict |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| **`edge-tts` (`hi-IN-SwaraNeural` / `MadhurNeural`)** | Natural conversational Hindi & Hinglish | Accurate when pre-verbalized via `hindi_numbers.py` at `rate="+0%"` | `1.3s`–`2.2s` per segment | Pure Python async, zero GPU needed | Free (`edge-tts` MIT wrapper; Microsoft Edge online TTS service) | **Selected (Primary)** |
| Open-source local neural Hindi TTS (e.g. VITS/MMS-TTS) | Robotic prosody on mixed Hinglish terms (`Groq`, `IPO`, `API`) | Requires custom phonemizer | `3s`–`8s` CPU + ~400MB model download | Heavy runner disk/RAM overhead | Apache/MIT | Not selected for V2.3.3 |
