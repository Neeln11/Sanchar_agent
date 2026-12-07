# V2.3.3 Runtime Benchmark

- **Strict Local Run Total**: **6m 34s** (`394s`)
- **LLM Preflight**: `2.15s` (`groq/openai/gpt-oss-120b`)
- **Per-Episode Render + Eval**: ~`40s` (`INTL_TOP5`), ~`90s` (`INDIA_TOP5_1` with `small` fallback), ~`130s` (`INDIA_TOP5_2` with `POST_GATE_REPAIR` + `small` fallback), ~`38s` (`FREE_AI_TOOL` with `base` fallback).
- **Scheduling Margin**: At `6m 34s` local (+ ~`2m` GitHub Actions setup/pip + ~`1m` uploads = ~`9.5m`), the `16:45 IST` trigger leaves only ~`5.5m` margin before `17:00 IST`. **Recommendation (do not change without approval)**: move cron trigger to **`16:30 IST`** once cloud acceptance passes.
