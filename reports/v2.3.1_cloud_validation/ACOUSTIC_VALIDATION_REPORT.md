# Acoustic Validation Report — V2.3.1 (`acoustic_validator.py`)

- **Engine:** `faster-whisper-tiny` (`device="cpu"`, `compute_type="int8"`, `beam_size=1`, `vad_filter=True`) reading `16kHz` mono PCM WAV extracted via FFmpeg (`numpy` array input, avoiding `PyAV` `metadata_errors` incompatibility).
- **Local Benchmark (`DAILY_20261205_04_FREE_AI_TOOL.mp4`):**
  - `status`: `EVALUATED`
  - `detected_language`: `hi` (`language_probability: 1.0`)
  - `segment_count`: `10`
  - `duplication_detected`: `false`
  - `critical_mismatch`: `false`
  - `runtime_sec`: **`4.13s`**
- **Cloud Benchmark (`47628938605`):** All 4 videos rendered + acoustically validated inside **`2m 18s`** total orchestrator step (`~4–6s` per video).
- **Calibration Note:** Threshold adjusted to flag only severe looping (`>=10`-word n-gram repeated `>=3` times) or empty/silent audio, accounting for Whisper `tiny` Hinglish/Devanagari ASR quirks. Subjective accent quality remains explicitly marked as requiring human listening.
