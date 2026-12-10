# V2.3.2 Runtime Benchmark

- **Strict Local Run Total**: **5m 38s** (`338s`)
- **LLM Preflight**: `0.668s` (`groq/openai/gpt-oss-120b`)
- **Acoustic `faster-whisper-small` Fallback**: `21.58s`–`32.05s` per video on CPU `int8` (`base` fallback: `5.28s`).
- **Scheduling Assessment**: At `5m 38s` local (+ ~2m runner/pip setup in GitHub Actions = ~7.5–8m), the existing `16:45 IST` cron-job.org trigger provides ~7m buffer before `17:00 IST`, which is tight when `faster-whisper-small` triggers on multiple slots. **Recommendation (do not change without approval)**: move trigger to `16:35 IST` if `small` fallback remains enabled, or keep `16:45 IST` once `base` resolves numbers cleanly.
