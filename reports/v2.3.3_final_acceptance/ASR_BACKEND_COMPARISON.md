# V2.3.3 ASR Backend Comparison

| Stage / Backend | Role | 52-Case Benchmark Result | CPU Runtime (per clip/segment) | GitHub Actions Compat | Notes |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Stage A: `faster-whisper-tiny` (`int8`)** | Fast initial clean + mixed check | Resolves simple digits & zero-number clips | `~1.2s`–`2.5s` | High (~75MB) | Fast first-pass filter; never trusts prompt leakage |
| **Stage B: `faster-whisper-base` (`int8`)** | Segment-level fallback | Recovers `100`, `1000000`, `10071`, `6000` on clean segments | `~2.5s`–`5.3s` | High (~145MB) | Outputs mixed Urdu/Romanized tokens normalized by `hindi_numbers.py` |
| **Stage C: `faster-whisper-small` (`int8`)** | Segment-level + Devanagari domain prompt | Recovers `15`, `2024`, `7` on `INDIA_TOP5_2`; misses `1971` on `INDIA_TOP5_1` | `~12s`–`23s` | Moderate (~480MB) | Alternative decoding (`initial_prompt="यह एक हिंदी समाचार रिपोर्ट है।"`, zero target numbers) |
| **52-Case Real-Audio Benchmark** | `40` pos + `12` neg | **62.5%** pos pass (`25/40`), **0.0%** false acceptance (`0/12`) | `8.11s` avg | CPU-only | Zero tolerance for wrong/omitted numbers |
