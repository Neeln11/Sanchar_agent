# Stage 1.1.1 — API Quota & Execution Report

- **Paid API Expenditure:** **₹0** (no billing enabled, no credits purchased, no unauthorized keys).
- **Configured Free-Tier Fallbacks (`llm_client.py`):**
  - Groq: `("openai/gpt-oss-120b", "qwen/qwen3.8-27b")`
  - Gemini: `("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-flash-latest")`
- **Observed Free-Tier Behavior:**
  - Rapid back-to-back calls with `TFE_LLM_CACHE=0` triggered temporary burst **HTTP 429** cooldowns across both `qwen/qwen3.8-27b` and `gemini-flash-lite-latest` during `task-7714`.
  - No invented reset times: burst limits recovered naturally during local CPU rendering windows (~20 min).
- **Remediation Applied:**
  - Preserved versioned disk caching in `llm_client.py` (invalidate only when script/evidence/prompt/validator changes).
  - Run local CPU acoustic diagnostics (such as `audit_roman_scrolls_rnnt_ctc.py`) during API cooldown windows instead of hammering rate-limited endpoints.
