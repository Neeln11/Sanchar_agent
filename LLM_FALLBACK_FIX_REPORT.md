# The Fact Engine V2.3.1 — LLM Fallback & Model Discovery Fix Report

## 1. Root Cause of Observed Live Failures

From the observed local strict preflight logs on `e04b74a`:
- `gemini-2.5-flash`, `gemini-2.5-flash-lite`, `gemini-2.0-flash`: returned HTTP `404` (`MODEL_NOT_FOUND`).
- `gemini-2.5-flash-preview-tts`: discovered because `"flash"` matched, then returned HTTP `400` (`INCOMPATIBLE_MODEL` — TTS audio-output model cannot serve text JSON evaluation).
- `gemini-flash-latest` / `gemini-flash-lite-latest`: timed out / exhausted the entire shared `25s` preflight budget.
- **Fallback starvation**: Because Gemini iterated 6 models × retries against a single unpartitioned global deadline, **0 seconds remained for Groq**, so no Groq request ever executed.

---

## 2. Fixes Implemented in [`llm_client.py`](file:///d:/GTA%206/llm_client.py)

1. **Filtered Model Discovery & Caching**:
   - `_is_gemini_text_model_eligible()` filters by `"generateContent" in supportedGenerationMethods` and excludes `tts`, `image`, `vision`, `embedding`, `aqa`, `robotics`, `computer-use`, `audio`, `native-audio`, `live`, `veo`, `imagen`.
   - `_is_groq_chat_model_eligible()` excludes `whisper`, `guard`, `tts`, `playai`, `safeguard`, `orpheus`.
   - `_MODEL_CACHE` caches the first verified working model per provider for the current pipeline run.
2. **Per-Provider Budget Caps & Shared 35s Deadline**:
   - Shared `time.monotonic()` global deadline (`35.0s`), with `gemini` capped at **`12.0s`** and `groq` reserved **`20.0s`** (`3.0s` overhead).
   - Individual HTTP request timeouts are dynamically clamped to `min(timeout_sec, remaining_provider_budget, remaining_global_budget)`.
   - `fallback_transition="fallback_to_groq"` is logged **only** when the provider transition actually occurs.
3. **Accurate HTTP 400 Classification & Sanitized Diagnostics**:
   - `_classify_http_error()` distinguishes `AUTHENTICATION_FAILED` (`api_key_invalid`), `INCOMPATIBLE_MODEL` (TTS/unsupported JSON), `CONTENT_BLOCKED`, `RATE_LIMITED`, `MODEL_NOT_FOUND`, and `BAD_REQUEST`.
   - Every `LLM_DIAG` entry records `duration_sec`, `total_elapsed_sec`, `remaining_global_budget_sec`, `remaining_provider_budget_sec`, sanitized `provider_error_code`, and `provider_error_message` with `redact_secrets()`.

---

## 3. Verification (Mocked vs. Live)

### Deterministic Mocked Suites (**68/68 Passed**)
- [`run_v23_regression_tests.py`](file:///d:/GTA%206/run_v23_regression_tests.py): **24/24 passed**
- [`run_negative_tests.py`](file:///d:/GTA%206/run_negative_tests.py): **16/16 passed**
- [`run_llm_fallback_tests.py`](file:///d:/GTA%206/run_llm_fallback_tests.py) → [`LLM_FALLBACK_TEST_RESULTS.json`](file:///d:/GTA%206/LLM_FALLBACK_TEST_RESULTS.json): **28/28 passed** (including all 14 new discovery, budget-isolation, timeout-clamping, HTTP 400, and credential-redaction tests).

### Live API Verification Status
- In this agent's isolated subshell, `GEMINI_API_KEY` and `GROQ_API_KEY` were not inherited from your interactive terminal (`key_present: false` in `LLM_LIVE_DIAGNOSTICS.json`), so live authenticated validation could not execute from the subshell.
- Run [`diagnose_llm.py`](file:///d:/GTA%206/diagnose_llm.py) in the PowerShell session where your keys are exported, followed by:
  ```powershell
  python daily_orchestrator.py --dry-run --strict-eval
  ```
  to verify live provider availability, `LLM_PROVIDER_PREFLIGHT.json`, and 100% evaluation coverage across all 4 videos.
