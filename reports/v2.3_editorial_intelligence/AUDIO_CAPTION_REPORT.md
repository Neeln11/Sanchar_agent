# Audio & Caption Report — V2.3 Sample Run

| Slot | Duration | Loudness (LUFS) | True Peak (dBFS) | Sample Rate | SRT Cues | Upload Audio Tag |
|---|---:|---:|---:|---:|---:|---|
| `01_INTL_TOP5` | `38.83s` | `-14.6` | `-1.0` | `48000 Hz` | `16` | `hi` (enforced) |
| `02_INDIA_TOP5_1` | `61.60s` | `-14.5` | `-0.9` | `48000 Hz` | `19` | `hi` (enforced) |
| `03_INDIA_TOP5_2` | `33.03s` | `-14.7` | `-1.0` | `48000 Hz` | `11` | `hi` (enforced) |
| `04_FREE_AI_TOOL` | `30.60s` | `-14.7` | `-1.0` | `48000 Hz` | `11` | `hi` (enforced) |

- **Pronunciation Dictionary (`pronunciation.py`):** Expanded with `HDFC`, `NFO`, `FII`, `S&P`, `Nifty`, `TMC`, `MEA`, `NHRC`, `UNSC`, `crore`, `lakh`, `bps`.
- **Caption Accessibility:** `youtube_uploader.py` now uploads `.srt` tracks idempotently (`upload_captions`) without risking duplicate video uploads.
- **Limitation:** Local Whisper/STT round-trip audio transcription was not run (not installed locally); synchronization is validated deterministically via `edge-tts` phrase timings and `parse_srt_file()` cue bounds (`<= 5.5s`, `0` overlaps).
