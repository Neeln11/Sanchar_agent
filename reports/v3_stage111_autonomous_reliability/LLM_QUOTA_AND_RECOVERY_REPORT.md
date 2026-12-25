# Stage 1.1.1 — LLM Quota & Recovery Report

## Live Routing Updated (`llm_client.py`)
- **Groq:** `("openai/gpt-oss-120b", "qwen/qwen3.8-27b")` — removed `openai/gpt-oss-20b` (consistently returned `EMPTY_RESPONSE`) and earlier `llama-3.3-70b-versatile` (HTTP 404).
- **Gemini:** `("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-flash-latest")` — moved `gemini-flash-latest` last due to frequent HTTP 429; earlier removed `gemini-2.5-flash` (HTTP 404 on `generateContent`).

## Key Improvement
- Decoupled JSON transport validation from Hindi content-gate validation so content-gate rejections (`HINDI_GATE_REJECTED`) never trigger provider cooldowns or `no_retry_permanent`.
- Measured live latencies during `task-7495`:
  - `qwen/qwen3.8-27b`: `1.29s–1.33s`
  - `openai/gpt-oss-120b`: `2.50s–3.72s`
  - `gemini-flash-lite-latest`: `1.57s–2.44s`
- Paid API spend: **₹0**. No billing activated, no account rotation.

## Remaining Free-Tier Constraints
- Groq `qwen/qwen3.8-27b` and `openai/gpt-oss-120b` hit burst HTTP 429 cooldowns when executing 3 consecutive topics × 3 revisions back-to-back.
- Gemini `gemini-flash-lite-latest` remained consistently responsive as fallback.
