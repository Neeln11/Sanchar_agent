# Stage 1.1.1 — LLM Provider Reliability & Live Model Audit

## Root Cause Found
- Groq `llama-3.3-70b-versatile` was NOT present in the live Groq model list, causing HTTP 404.
- Gemini `gemini-2.5-flash` returned `404 MODEL_NOT_FOUND` on `generateContent` during live autonomous testing (`task-7311`).
- Gemini `gemini-flash-latest` hit HTTP 429 rate limits repeatedly on `task-7330`.

## Fixes Applied (`llm_client.py`)
- Updated `DEFAULT_GROQ_FALLBACKS`: `("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")`
- Updated `DEFAULT_GEMINI_FALLBACKS`: `("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash-lite")` (removed `gemini-2.5-flash` after live 404).

## Live Evidence
- Groq `qwen/qwen3.8-27b` returned HTTP 200 (zero 404s) in both `task-7311` and `task-7330`.
- Groq `openai/gpt-oss-120b` returned HTTP 200 and generated fluent Hindi numbers (`एक लाख छियालीस हजार साल` for `146,000-year-old`).
- Gemini `gemini-flash-lite-latest` successfully generated BOTH validated live autonomous scripts:
  - `s111_auto_a1` (`3.094s`, `est=38.92s`)
  - `s111_auto_b1` (`2.625s`, `est=53.04s`)
- Free-tier budget maintained: ₹0 spent, no billing activated.
