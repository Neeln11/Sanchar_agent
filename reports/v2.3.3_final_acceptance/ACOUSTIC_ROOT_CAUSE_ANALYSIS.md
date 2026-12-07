# V2.3.3 Acoustic Root Cause Analysis

1. **Whole-File Mixed-Audio Drift**: Transcribing 30–38s BGM-mixed MP4 audio with `vad_filter=True` caused `faster-whisper` to drift into Urdu/Romanized hallucinations on trailing sentences.
2. **Unverbalized Digits in Hindi TTS**: Sending raw grouped digits (`10,071`, `16,649`, `100+`) at `rate="+6%"` caused Edge-TTS to rush numbers; deterministic Hindi verbalization (`verbalize_hindi_text`) + `rate="+0%"` on numeric segments resolved `100`, `10,071`, `43,000`, `6,000`, and `1 million`.
3. **Clean vs Mixed Verification**: Persisting `{ep_id}_clean_voice.wav` and `{ep_id}_clean_segments.json` enabled Stage A clean verification + Stage B/C segment-level fallback without BGM interference, while still verifying mixed MP4 intelligibility.
4. **Remaining ASR Ceiling**: On `1971` (`उन्नीस सौ इकहत्तर`) and complex 5-digit numbers (`16,649`), `faster-whisper` (`tiny`/`base`/`small` `int8`) still occasionally mis-transcribes; the fail-closed gate correctly marks these `INCONCLUSIVE` rather than fabricating matches.
