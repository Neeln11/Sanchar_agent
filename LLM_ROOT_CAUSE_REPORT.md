# The Fact Engine V2.3.1 — LLM Evaluation & Claim Verification Root Cause Report

## 1. Executive Summary

Cloud dry-run inspection of `quality_reports.json` and `claim_verification.json` from branch `v2.3-editorial-intelligence` revealed two critical gaps before production merge:

1. **Mandatory LLM Evaluation Returned `NOT_EVALUATED` (`"LLM call returned empty"`)**:
   All four cloud-rendered episodes scored `86/100` (`evaluation_coverage_pct: 90.0%`, `mandatory_eval_complete: false`). Because `quality_gate.py` checks `if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GROQ_API_KEY"))` before calling `call_llm_polish`, at least one secret was present in the GitHub Actions environment, yet `call_llm_polish()` returned `None`.
2. **Circular Google News RSS Claim Verification (`DAILY_20261206_03_INDIA_TOP5_2`)**:
   `extract_article_evidence()` skipped URL resolution whenever `news.google.com` appeared in the URL, accepted `cand.get("summary") or rewritten` (feeding the rewritten claim back as its own evidence when RSS summary was empty), and `verify_claim_against_evidence()` promoted `rss_summary_only_google_redirect` claims to `VERIFIED`.

---

## 2. Exact Root Causes Identified

### A. `call_llm_polish` Silent Failures (`content_brain.py` / `quality_gate.py`)
- **No structured error logging**: `call_llm_polish` caught `Exception` and printed only `type(exc).__name__` (`LLM_GEMINI_WARN` / `LLM_GROQ_WARN`) to stdout, discarding HTTP status codes (`401`, `403`, `404`, `429`, `5xx`), `Retry-After` headers, response validation errors, and block reasons.
- **No transient retry or jittered backoff**: Transient `429`, `5xx`, and timeout errors failed immediately without bounded retry or `Retry-After` respect.
- **Spoofed browser User-Agent on Groq API**: Sending `User-Agent: Mozilla/5.0` to `https://api.groq.com/openai/v1/chat/completions` risks WAF/bot-filter rejections (`403`) compared to standard API client headers (`TheFactEngine/2.3`).
- **No model-list discovery or configurable model IDs**: Hardcoded `gemini-2.5-flash` / `gemini-2.0-flash` and `llama-3.3-70b-versatile` with no env overrides (`GEMINI_MODEL`, `GROQ_MODEL`) or model-list discovery fallback on `404`.
- **Weak JSON schema**: `run_llm_editorial_review()` previously requested only 3 fields and defaulted missing keys to `3` (`obj.get("editorial_0_5", 3)`).

### B. Unverified RSS Redirect Claims (`content_brain.py`)
- `extract_article_evidence()` returned `method="rss_summary_only_google_redirect"` with `canonical_url=""` without attempting redirect/canonical URL resolution.
- `select_focused_stories()` passed `cand.get("summary") or rewritten` as `fallback_summary`, enabling circular self-verification when `summary` was absent.
- `verify_claim_against_evidence()` marked uncorroborated `rss_summary_only_google_redirect` financial/numerical claims as `VERIFIED`.

---

## 3. Fixes Implemented

1. **[`llm_client.py`](file:///d:/GTA%206/llm_client.py)**:
   - Added `LLM_DIAG` structured diagnostic logging with explicit error categories (`API_KEY_MISSING`, `AUTHENTICATION_FAILED`, `PERMISSION_DENIED`, `MODEL_NOT_FOUND`, `RATE_LIMITED`, `REQUEST_TIMEOUT`, `SERVER_ERROR`, `EMPTY_RESPONSE`, `INVALID_JSON`, `INVALID_SCHEMA`, `CONTENT_BLOCKED`) and automatic secret redaction (`redact_secrets`).
   - Added bounded exponential backoff with jitter, `Retry-After` support, 35s evaluation budget, no repeated retries on `401`/`403`, configurable primary/fallback providers & models (`LLM_PRIMARY_PROVIDER`, `GEMINI_MODEL`, `GROQ_MODEL`), and authenticated model-list discovery on `404`.
   - Added `validate_editorial_eval_response()` and `run_llm_preflight()`.
2. **[`quality_gate.py`](file:///d:/GTA%206/quality_gate.py)**:
   - Updated `run_llm_editorial_review()` to pass the full narration, captions, opening hook, visual scenes, and supporting evidence, requiring strict JSON validation (`hook_engagement_0_5`, `editorial_originality_0_5`, `storytelling_0_5`, `factual_consistency_0_5`, `weaknesses`, `supporting_reasoning`, `evaluation_status: "EVALUATED"`).
3. **[`daily_orchestrator.py`](file:///d:/GTA%206/daily_orchestrator.py) & [`.github/workflows/daily_fact_engine.yml`](file:///d:/GTA%206/.github/workflows/daily_fact_engine.yml)**:
   - Added `--strict-eval` (`strict_eval: true` default in `workflow_dispatch`), failing closed before rendering if `run_llm_preflight()` fails, and enforcing `require_mandatory_eval=True` while keeping `dry_run` uploads/state mutations disabled.
4. **[`content_brain.py`](file:///d:/GTA%206/content_brain.py)**:
   - Added `_resolve_google_news_url()` best-effort redirect/canonical resolution, removed circular `rewritten` fallback, and ensured uncorroborated Google News RSS redirects with financial/numerical or high-impact claims are rejected as `UNSUPPORTED` (`RSS_SUMMARY_INSUFFICIENT`).

---

## 4. Local Verification Status

- `run_v23_regression_tests.py`: **24/24 passed**
- `run_negative_tests.py`: **16/16 passed**
- `run_llm_fallback_tests.py`: **14/14 passed**
- Local `LLM_PROVIDER_PREFLIGHT.json`: `available: false` (`API_KEY_MISSING` — `GEMINI_API_KEY` and `GROQ_API_KEY` are stored in GitHub Repository Secrets, not local env). Live provider preflight and strict cloud validation run next via GitHub Actions `workflow_dispatch` (`dry_run: true`, `strict_eval: true`).
