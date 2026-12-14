# Long-Form Hindi CPU Benchmark Report (Stage 0 Task 4)

## 1. Environment & Configuration
- **TTS:** `ai4bharat/IndicF5` (`fb652a96e508091045890dae5bb99fe511facbcf`, `nfe_step=8`), authorized owner narrator voice (`assets/reference_voice_hi.wav`).
- **ASR:** `ai4bharat/indic-conformer-600m-multilingual` (RNNT/CTC ONNX CPU).
- **Local CPU:** Windows 11, 12 logical cores (`i5-12450H`), 16 GB RAM (`TFE_FORCE_CPU=1`).
- **Cloud Linux CPU:** GitHub Actions `ubuntu-latest`, 4 vCPUs (`x86_64`), 16 GB RAM.
- **Private Review WAVs:** Saved locally under `reports/v3_stage0_final_acceptance/private_audio/` (gitignored; excluded from cloud artifacts).

## 2. Local CPU Benchmark Results (`LONGFORM_BENCHMARK_local.json`, `task-6373`)
- **Model Load Times:** TTS `31.94s`, ASR `17.35s` | **Peak RAM:** `4,369.7 MB`

| Case ID | Segments | Audio Dur | Synth Time | RTF | ASR Time | Verdict | Similarity | WER | CER | Clipped | Max Silence |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `sci_60s` | 9 | `66.17s` | `327.23s` | `4.95` | `34.14s` | `PASSED` | `0.992` | `0.011` | `0.002` | `0` | `1.3s` |
| `facts_60s` | 9 | `67.05s` | `332.85s` | `4.96` | `36.46s` | `PASSED` | `0.955` | `0.041` | `0.049` | `0` | `1.5s` |
| `moral_180s` | 23 | `156.92s` | `783.34s` | `4.99` | `93.40s` | `PASSED` | `0.954` | `0.039` | `0.052` | `0` | `1.4s` |
| `adv_180s` | 22 | `160.92s` | `795.11s` | `4.94` | `89.41s` | `PASSED` | `0.976` | `0.032` | `0.015` | `0` | `1.4s` |

All 4 compositions had `unintelligible_segments=[]`, `duplication_detected=False`, `unexpected_trailing_speech=False`, `0` clipped samples, and no excessive silence (`<= 1.5s`).

## 3. Cloud Linux CPU Benchmark Results (Cold vs Warm Cache)
- **Cold Cache (`49221670211`, `sci_60s`):**
  - TTS load `25.23s`, ASR load `20.37s`, Peak RAM `4,072.1 MB`, Total job `8m 54s`.
  - `sci_60s` (`66.17s`): Synth `341.72s` (`RTF=5.16`), ASR `24.77s`, Similarity `0.991`, `WER=0.011`, `CER=0.004`, `0` clipped, `1.5s` max silence. (Validator flagged `FAILED` on one negation/entity boundary check despite `99.1%` similarity.)
- **Warm Cache (`49221673912`, `sci_60s,moral_180s`):**
  - TTS load `8.46s`, ASR load `2.19s`, Peak RAM `5,463.8 MB`, Total job `20m 23s`.
  - `sci_60s` (`66.17s`): Synth `289.29s` (`RTF=4.37`), ASR `30.34s`, `verdict=PASSED`, Similarity `0.992`, `WER=0.014`, `CER=0.003`, `0` clipped, `1.3s` max silence.
  - `moral_180s` (`156.92s`): Synth `697.97s` (`RTF=4.45`), ASR `70.00s`, Similarity `0.955`, `WER=0.035`, `CER=0.053`, `0` clipped, `1.3s` max silence.

## 4. Human Review Requirement
`AUDIO_PLAYBACK_BY_HUMAN_NOT_PERFORMED`: Automated metrics confirm intelligibility (`95.4%–99.2%` similarity, `0` clipping), and all four local WAV files are linked in `OWNER_VIDEO_AND_AUDIO_REVIEW.html` for mandatory owner listening review before Stage 1.
