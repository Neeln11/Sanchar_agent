import hashlib
import json
import os
import random
import re
import socket
import time
import urllib.error
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LLM_CACHE_PATH = os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "llm_response_cache.json")
CACHE_PROMPT_VERSION = "v2.3.4_quota_v1"

ERROR_CATEGORIES = {
    "API_KEY_MISSING",
    "AUTHENTICATION_FAILED",
    "PERMISSION_DENIED",
    "MODEL_NOT_FOUND",
    "INCOMPATIBLE_MODEL",
    "BAD_REQUEST",
    "RATE_LIMITED",
    "REQUEST_TIMEOUT",
    "SERVER_ERROR",
    "EMPTY_RESPONSE",
    "INVALID_JSON",
    "INVALID_SCHEMA",
    "CONTENT_BLOCKED",
}

DEFAULT_GEMINI_FALLBACKS = ("gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash-lite")
DEFAULT_GROQ_FALLBACKS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b")

GEMINI_EXCLUDED_MARKERS = (
    "tts", "image", "vision", "embedding", "aqa", "robotics",
    "computer-use", "audio", "native-audio", "live", "veo", "imagen",
)
GROQ_EXCLUDED_MARKERS = (
    "whisper", "guard", "tts", "playai", "safeguard", "orpheus",
)

PROVIDER_BUDGET_SEC = {
    "gemini": 18.0,
    "groq": 14.0,
}

_DIAGNOSTIC_HISTORY = []
_MODEL_CACHE = {}
_DEAD_MODELS = set()
_PROVIDER_COOLDOWN_UNTIL = {}
_CONSECUTIVE_429 = {}
_LAST_CALL_TS = {}
_RESPONSE_CACHE = {}
_DISK_CACHE_LOADED = False
_STAGE_CTX = {"slot_id": "global", "stage": "general"}
_LLM_USAGE = {
    "total_requests": 0,
    "cache_hits": 0,
    "est_prompt_tokens": 0,
    "est_completion_tokens": 0,
    "providers": {},
    "by_model": {},
    "by_stage": {},
}


def redact_secrets(text):
    """Strip API keys, bearer tokens, and query-string secrets from diagnostic logs."""
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"(key=)[^&\s\"']+", r"\1[REDACTED]", s, flags=re.IGNORECASE)
    s = re.sub(r"(Bearer\s+)[A-Za-z0-9._\-]+", r"\1[REDACTED]", s, flags=re.IGNORECASE)
    s = re.sub(r"\bAIza[0-9A-Za-z\-_]{16,}\b", "[REDACTED_GEMINI_KEY]", s)
    s = re.sub(r"\bgsk_[0-9A-Za-z]{16,}\b", "[REDACTED_GROQ_KEY]", s)
    return s


def get_llm_diagnostics():
    return list(_DIAGNOSTIC_HISTORY)


def clear_llm_diagnostics():
    _DIAGNOSTIC_HISTORY.clear()


def reset_llm_cache():
    global _DISK_CACHE_LOADED
    _MODEL_CACHE.clear()
    _DEAD_MODELS.clear()
    _PROVIDER_COOLDOWN_UNTIL.clear()
    _CONSECUTIVE_429.clear()
    _LAST_CALL_TS.clear()
    _RESPONSE_CACHE.clear()
    _DISK_CACHE_LOADED = False


def set_llm_stage_context(slot_id="global", stage="general"):
    _STAGE_CTX["slot_id"] = str(slot_id or "global")
    _STAGE_CTX["stage"] = str(stage or "general")


def _est_tokens(text):
    return max(1, (len(str(text or "")) + 3) // 4)


def _load_disk_cache():
    global _DISK_CACHE_LOADED
    if _DISK_CACHE_LOADED or os.environ.get("TFE_LLM_DISK_CACHE", "1") == "0":
        _DISK_CACHE_LOADED = True
        return
    _DISK_CACHE_LOADED = True
    if os.path.exists(LLM_CACHE_PATH):
        try:
            with open(LLM_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                _RESPONSE_CACHE.update(data)
        except Exception:
            pass


def _save_disk_cache():
    if os.environ.get("TFE_LLM_DISK_CACHE", "1") == "0":
        return
    try:
        os.makedirs(os.path.dirname(LLM_CACHE_PATH), exist_ok=True)
        # Keep bounded cache (latest 400 entries)
        if len(_RESPONSE_CACHE) > 400:
            for k in list(_RESPONSE_CACHE.keys())[:-400]:
                _RESPONSE_CACHE.pop(k, None)
        with open(LLM_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_RESPONSE_CACHE, f, ensure_ascii=False)
    except Exception:
        pass


def get_llm_usage_stats():
    return {
        "total_requests": _LLM_USAGE["total_requests"],
        "cache_hits": _LLM_USAGE["cache_hits"],
        "est_prompt_tokens": _LLM_USAGE["est_prompt_tokens"],
        "est_completion_tokens": _LLM_USAGE["est_completion_tokens"],
        "providers": {k: dict(v) for k, v in _LLM_USAGE["providers"].items()},
        "by_model": {k: dict(v) for k, v in _LLM_USAGE["by_model"].items()},
        "by_stage": {k: dict(v) for k, v in _LLM_USAGE["by_stage"].items()},
    }


def export_llm_consumption_report(output_path):
    rep = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **get_llm_usage_stats(),
    }
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)
    return rep


def reset_llm_usage_stats():
    _LLM_USAGE["total_requests"] = 0
    _LLM_USAGE["cache_hits"] = 0
    _LLM_USAGE["est_prompt_tokens"] = 0
    _LLM_USAGE["est_completion_tokens"] = 0
    _LLM_USAGE["providers"].clear()
    _LLM_USAGE["by_model"].clear()
    _LLM_USAGE["by_stage"].clear()


def _record_diag(entry):
    clean = {k: (redact_secrets(v) if isinstance(v, str) else v) for k, v in entry.items()}
    _DIAGNOSTIC_HISTORY.append(clean)
    print(
        f"LLM_DIAG provider={clean.get('provider')} model={clean.get('model')} "
        f"attempt={clean.get('attempt')} status={clean.get('http_status')} "
        f"category={clean.get('error_category')} req_dur={clean.get('duration_sec')}s "
        f"elapsed={clean.get('total_elapsed_sec')}s rem_global={clean.get('remaining_global_budget_sec')}s "
        f"rem_prov={clean.get('remaining_provider_budget_sec')}s "
        f"retry={clean.get('retry_decision')} fallback={clean.get('fallback_transition')} "
        f"validation={clean.get('response_validation_status')}"
    )
    return clean


def _parse_provider_error(body_text):
    """Extract sanitized provider error code and message from JSON error body."""
    if not body_text:
        return None, ""
    try:
        obj = json.loads(body_text)
        err = obj.get("error") if isinstance(obj, dict) else None
        if isinstance(err, dict):
            code = str(err.get("status") or err.get("code") or err.get("type") or "")[:40] or None
            msg = redact_secrets(str(err.get("message") or ""))[:160]
            return code, msg
    except Exception:
        pass
    return None, redact_secrets(str(body_text))[:160]


def _classify_http_error(code, body_text=""):
    low = (body_text or "").lower()
    if code == 401:
        return "AUTHENTICATION_FAILED"
    if code == 403:
        if "api key" in low or "api_key_invalid" in low or "invalid" in low:
            return "AUTHENTICATION_FAILED"
        return "PERMISSION_DENIED"
    if code == 404:
        return "MODEL_NOT_FOUND"
    if code == 429:
        return "RATE_LIMITED"
    if 500 <= code <= 599:
        return "SERVER_ERROR"
    if code == 400:
        if "api key" in low or "api_key_invalid" in low or "invalid_api_key" in low:
            return "AUTHENTICATION_FAILED"
        if any(x in low for x in ("modalities", "tts", "audio output", "does not support", "unsupported", "not support json")):
            return "INCOMPATIBLE_MODEL"
        if "model" in low and ("not found" in low or "unknown model" in low):
            return "MODEL_NOT_FOUND"
        if any(x in low for x in ("safety", "blocked", "prohibited")):
            return "CONTENT_BLOCKED"
        if any(x in low for x in ("quota", "rate limit")):
            return "RATE_LIMITED"
        return "BAD_REQUEST"
    return "SERVER_ERROR"


def _is_transient(category):
    return category in ("RATE_LIMITED", "REQUEST_TIMEOUT", "SERVER_ERROR")


def _parse_retry_after(headers):
    if not headers:
        return None
    ra = headers.get("Retry-After") or headers.get("retry-after")
    if not ra:
        return None
    try:
        return max(0.0, float(ra))
    except Exception:
        return None


def _compute_backoff(attempt, retry_after=None, remaining_budget=5.0):
    base = min(4.0, (0.75 * (2 ** max(0, attempt - 1))) + random.uniform(0.05, 0.25))
    delay = max(base, retry_after) if retry_after is not None else base
    return max(0.0, min(delay, max(0.0, remaining_budget - 0.5)))


def _is_gemini_text_model_eligible(model_id, supported_methods=None):
    low = (model_id or "").lower()
    if not low or any(ex in low for ex in GEMINI_EXCLUDED_MARKERS):
        return False
    if supported_methods is not None and "generateContent" not in supported_methods:
        return False
    return ("gemini" in low) or ("gemma" in low)


def _is_groq_chat_model_eligible(model_id):
    low = (model_id or "").lower()
    if not low or any(ex in low for ex in GROQ_EXCLUDED_MARKERS):
        return False
    return any(tok in low for tok in ("gpt-oss", "llama", "qwen", "mixtral", "gemma"))


def _discover_gemini_models(api_key, timeout_sec=5.0):
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=max(1.0, timeout_sec)) as r:
            data = json.loads(r.read().decode("utf-8"))
        flash_models, other_models = [], []
        for m in data.get("models", []):
            name = (m.get("name") or "").replace("models/", "")
            methods = m.get("supportedGenerationMethods") or []
            if not _is_gemini_text_model_eligible(name, methods):
                continue
            if "flash" in name.lower():
                flash_models.append(name)
            else:
                other_models.append(name)
        return (flash_models + other_models)[:4]
    except Exception:
        return []


def _discover_groq_models(api_key, timeout_sec=5.0):
    try:
        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json", "User-Agent": "TheFactEngine/2.3"},
        )
        with urllib.request.urlopen(req, timeout=max(1.0, timeout_sec)) as r:
            data = json.loads(r.read().decode("utf-8"))
        preferred, others = [], []
        for m in data.get("data", []):
            mid = m.get("id") or ""
            if not _is_groq_chat_model_eligible(mid):
                continue
            if mid in ("openai/gpt-oss-120b", "openai/gpt-oss-20b") or "llama-3.3-70b" in mid:
                preferred.append(mid)
            else:
                others.append(mid)
        return (preferred + others)[:4]
    except Exception:
        return []


def _select_models_for_provider(provider, api_key, remaining_prov_budget):
    models = []
    cached = _MODEL_CACHE.get(provider)
    if cached and (provider, cached) not in _DEAD_MODELS:
        models.append(cached)
    env_var = "GEMINI_MODEL" if provider == "gemini" else "GROQ_MODEL"
    env_m = os.environ.get(env_var, "").strip()
    if env_m and env_m not in models and (provider, env_m) not in _DEAD_MODELS:
        if (provider == "gemini" and _is_gemini_text_model_eligible(env_m)) or (provider == "groq" and _is_groq_chat_model_eligible(env_m)):
            models.append(env_m)
    fallbacks = DEFAULT_GEMINI_FALLBACKS if provider == "gemini" else DEFAULT_GROQ_FALLBACKS
    for fb in fallbacks:
        if fb not in models and (provider, fb) not in _DEAD_MODELS:
            models.append(fb)
    if len(models) < 2 and remaining_prov_budget > 2.5:
        disc_timeout = min(4.0, remaining_prov_budget * 0.35)
        discovered = _discover_gemini_models(api_key, disc_timeout) if provider == "gemini" else _discover_groq_models(api_key, disc_timeout)
        for dm in discovered:
            if dm not in models and (provider, dm) not in _DEAD_MODELS:
                models.append(dm)
    return models[:3]


def _invoke_provider_once(provider, model, prompt_text, api_key, timeout_sec=10.0):
    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        body = json.dumps({"contents": [{"parts": [{"text": prompt_text}]}]}).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout_sec) as r:
            status = getattr(r, "status", 200) or 200
            d = json.loads(r.read().decode("utf-8"))
        fb = d.get("promptFeedback") or {}
        if fb.get("blockReason"):
            return status, "", "CONTENT_BLOCKED"
        cands = d.get("candidates") or []
        if not cands:
            return status, "", "EMPTY_RESPONSE"
        if cands[0].get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST"):
            return status, "", "CONTENT_BLOCKED"
        parts = (cands[0].get("content") or {}).get("parts") or []
        txt = "".join(p.get("text", "") for p in parts).strip()
        if not txt:
            return status, "", "EMPTY_RESPONSE"
        return status, txt, None

    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt_text}],
        "temperature": 0.2,
    }).encode("utf-8")
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "TheFactEngine/2.3",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as r:
        status = getattr(r, "status", 200) or 200
        d = json.loads(r.read().decode("utf-8"))
    choices = d.get("choices") or []
    if not choices:
        return status, "", "EMPTY_RESPONSE"
    if choices[0].get("finish_reason") == "content_filter":
        return status, "", "CONTENT_BLOCKED"
    txt = ((choices[0].get("message") or {}).get("content") or "").strip()
    if not txt:
        return status, "", "EMPTY_RESPONSE"
    return status, txt, None


def call_llm_structured(prompt_text, validator_fn=None, timeout_sec=10.0, max_budget_sec=35.0, max_retries_per_model=2, provider_budgets=None, use_cache=True, cache_scope="default"):
    """Call primary/fallback LLM providers with quota-aware circuit breaker, response cache, shared deadline, and strict validation."""
    start_t = time.monotonic()
    global_deadline = start_t + max_budget_sec
    budgets = provider_budgets or PROVIDER_BUDGET_SEC
    p_tokens = _est_tokens(prompt_text)
    st_key = f"{_STAGE_CTX['slot_id']}::{_STAGE_CTX['stage']}"
    st_stat = _LLM_USAGE["by_stage"].setdefault(st_key, {"requests": 0, "cache_hits": 0, "est_tokens": 0})

    # Check deterministic prompt/rule-versioned cache (skip for trivial unit-test probe "test")
    allow_cache = use_cache and prompt_text not in ("test", "test1", "test2") and os.environ.get("TFE_LLM_CACHE", "1") != "0"
    cache_key = None
    if allow_cache:
        _load_disk_cache()
        cache_key = hashlib.sha256(f"{CACHE_PROMPT_VERSION}:{cache_scope}:{prompt_text}".encode("utf-8")).hexdigest()
        cached = _RESPONSE_CACHE.get(cache_key)
        if isinstance(cached, dict) and cached.get("text"):
            c_txt = cached["text"]
            if validator_fn is None:
                _LLM_USAGE["cache_hits"] += 1
                st_stat["cache_hits"] += 1
                return {"ok": True, "text": c_txt, "parsed": None, "provider": cached.get("provider"), "model": cached.get("model"), "error_category": "OK", "cached": True, "diagnostics": []}
            ok_v, parsed_v, _ = validator_fn(c_txt)
            if ok_v:
                _LLM_USAGE["cache_hits"] += 1
                st_stat["cache_hits"] += 1
                return {"ok": True, "text": c_txt, "parsed": parsed_v, "provider": cached.get("provider"), "model": cached.get("model"), "error_category": "OK", "cached": True, "diagnostics": []}
            _RESPONSE_CACHE.pop(cache_key, None)

    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    primary = os.environ.get("LLM_PRIMARY_PROVIDER", "groq").strip().lower()
    order = ["gemini", "groq"] if primary == "gemini" else ["groq", "gemini"]

    keys = {"gemini": gem_key, "groq": groq_key}
    attempts_diag = []
    last_error = "API_KEY_MISSING"

    for p_idx, provider in enumerate(order):
        now_t = time.monotonic()
        rem_global = global_deadline - now_t
        if rem_global <= 0.5:
            last_error = "REQUEST_TIMEOUT"
            break

        next_provider = order[p_idx + 1] if p_idx + 1 < len(order) else None
        cooldown_until = _PROVIDER_COOLDOWN_UNTIL.get(provider, 0.0)
        if now_t < cooldown_until and next_provider and keys.get(next_provider):
            last_error = "RATE_LIMITED"
            d = _record_diag({
                "provider": provider, "model": "cooldown", "attempt": 0, "http_status": 429,
                "error_category": "RATE_LIMITED", "duration_sec": 0.0,
                "total_elapsed_sec": round(now_t - start_t, 3),
                "remaining_global_budget_sec": round(max(0.0, rem_global), 3),
                "remaining_provider_budget_sec": 0.0,
                "retry_decision": "cooldown_active",
                "fallback_transition": f"fallback_to_{next_provider}",
                "response_validation_status": "NOT_RECEIVED",
            })
            attempts_diag.append(d)
            continue

        prov_cap = float(budgets.get(provider, 15.0))
        prov_deadline = global_deadline if (provider_budgets is None and not next_provider) else min(global_deadline, now_t + prov_cap)
        api_key = keys.get(provider, "")

        if not api_key:
            d = _record_diag({
                "provider": provider, "model": "none", "attempt": 0, "http_status": None,
                "error_category": "API_KEY_MISSING", "duration_sec": 0.0,
                "total_elapsed_sec": round(now_t - start_t, 3),
                "remaining_global_budget_sec": round(max(0.0, rem_global), 3),
                "remaining_provider_budget_sec": 0.0,
                "retry_decision": "no_retry_permanent",
                "fallback_transition": f"fallback_to_{next_provider}" if next_provider else "exhausted",
                "response_validation_status": "NOT_RECEIVED",
            })
            attempts_diag.append(d)
            continue

        models = _select_models_for_provider(provider, api_key, prov_deadline - time.monotonic())
        provider_done = False

        for m_idx, model in enumerate(models):
            if provider_done:
                break
            is_last_model = (m_idx == len(models) - 1)

            for attempt in range(1, max_retries_per_model + 1):
                cur_t = time.monotonic()
                rem_global = global_deadline - cur_t
                rem_prov = prov_deadline - cur_t
                rem_eff = min(rem_global, rem_prov)

                if rem_eff <= 0.4:
                    last_error = "REQUEST_TIMEOUT"
                    provider_done = True
                    d = _record_diag({
                        "provider": provider, "model": model, "attempt": attempt, "http_status": None,
                        "error_category": "REQUEST_TIMEOUT", "duration_sec": 0.0,
                        "total_elapsed_sec": round(cur_t - start_t, 3),
                        "remaining_global_budget_sec": round(max(0.0, rem_global), 3),
                        "remaining_provider_budget_sec": round(max(0.0, rem_prov), 3),
                        "retry_decision": "budget_exhausted",
                        "fallback_transition": f"fallback_to_{next_provider}" if (next_provider and rem_global > 0.5) else "exhausted",
                        "response_validation_status": "NOT_RECEIVED",
                    })
                    attempts_diag.append(d)
                    break

                req_timeout = min(timeout_sec, max(0.5, rem_eff - 0.1))
                t0 = time.monotonic()
                http_status = None
                retry_after = None
                err_cat = None
                prov_err_code = None
                prov_err_msg = ""
                raw_txt = None
                val_status = "NOT_RECEIVED"

                try:
                    last_ts = _LAST_CALL_TS.get(provider, 0.0)
                    min_gap = 0.35 if provider == "groq" else 0.2
                    if last_ts > 0 and (cur_t - last_ts) < min_gap and rem_eff > 2.0:
                        time.sleep(min(min_gap - (cur_t - last_ts), 0.35))
                    _LAST_CALL_TS[provider] = time.monotonic()
                    _LLM_USAGE["total_requests"] += 1
                    _LLM_USAGE["est_prompt_tokens"] += p_tokens
                    st_stat["requests"] += 1
                    st_stat["est_tokens"] += p_tokens
                    p_stat = _LLM_USAGE["providers"].setdefault(provider, {"requests": 0, "success": 0, "failures": 0, "rate_limited": 0, "circuit_breaker_trips": 0, "est_prompt_tokens": 0, "est_completion_tokens": 0})
                    p_stat["requests"] += 1
                    p_stat["est_prompt_tokens"] += p_tokens
                    m_stat = _LLM_USAGE["by_model"].setdefault(f"{provider}:{model}", {"requests": 0, "success": 0, "failures": 0, "est_tokens": 0})
                    m_stat["requests"] += 1
                    m_stat["est_tokens"] += p_tokens
                    http_status, raw_txt, proto_err = _invoke_provider_once(
                        provider, model, prompt_text, api_key, timeout_sec=req_timeout
                    )
                    if proto_err:
                        err_cat = proto_err
                        val_status = proto_err
                    elif validator_fn is not None:
                        ok_v, parsed_v, v_err = validator_fn(raw_txt)
                        if ok_v:
                            _MODEL_CACHE[provider] = model
                            _CONSECUTIVE_429[provider] = 0
                            c_tokens = _est_tokens(raw_txt)
                            _LLM_USAGE["est_completion_tokens"] += c_tokens
                            p_stat["success"] += 1
                            p_stat["est_completion_tokens"] += c_tokens
                            m_stat["success"] += 1
                            m_stat["est_tokens"] += c_tokens
                            st_stat["est_tokens"] += c_tokens
                            if cache_key:
                                _RESPONSE_CACHE[cache_key] = {"text": raw_txt, "provider": provider, "model": model, "cached_at": time.time()}
                                _save_disk_cache()
                            end_t = time.monotonic()
                            d = _record_diag({
                                "provider": provider, "model": model, "attempt": attempt, "http_status": http_status,
                                "error_category": "OK", "duration_sec": round(end_t - t0, 3),
                                "total_elapsed_sec": round(end_t - start_t, 3),
                                "remaining_global_budget_sec": round(max(0.0, global_deadline - end_t), 3),
                                "remaining_provider_budget_sec": round(max(0.0, prov_deadline - end_t), 3),
                                "retry_decision": "none", "fallback_transition": "none",
                                "response_validation_status": "VALID",
                            })
                            attempts_diag.append(d)
                            return {"ok": True, "text": raw_txt, "parsed": parsed_v, "provider": provider, "model": model, "error_category": "OK", "cached": False, "diagnostics": attempts_diag}
                        err_cat = v_err or "INVALID_SCHEMA"
                        val_status = err_cat
                    else:
                        _MODEL_CACHE[provider] = model
                        _CONSECUTIVE_429[provider] = 0
                        c_tokens = _est_tokens(raw_txt)
                        _LLM_USAGE["est_completion_tokens"] += c_tokens
                        p_stat["success"] += 1
                        p_stat["est_completion_tokens"] += c_tokens
                        m_stat["success"] += 1
                        m_stat["est_tokens"] += c_tokens
                        st_stat["est_tokens"] += c_tokens
                        if cache_key:
                            _RESPONSE_CACHE[cache_key] = {"text": raw_txt, "provider": provider, "model": model, "cached_at": time.time()}
                            _save_disk_cache()
                        end_t = time.monotonic()
                        d = _record_diag({
                            "provider": provider, "model": model, "attempt": attempt, "http_status": http_status,
                            "error_category": "OK", "duration_sec": round(end_t - t0, 3),
                            "total_elapsed_sec": round(end_t - start_t, 3),
                            "remaining_global_budget_sec": round(max(0.0, global_deadline - end_t), 3),
                            "remaining_provider_budget_sec": round(max(0.0, prov_deadline - end_t), 3),
                            "retry_decision": "none", "fallback_transition": "none",
                            "response_validation_status": "VALID",
                        })
                        attempts_diag.append(d)
                        return {"ok": True, "text": raw_txt, "parsed": None, "provider": provider, "model": model, "error_category": "OK", "cached": False, "diagnostics": attempts_diag}
                except urllib.error.HTTPError as he:
                    http_status = getattr(he, "code", None)
                    retry_after = _parse_retry_after(getattr(he, "headers", None))
                    try:
                        body_err = he.read().decode("utf-8", errors="ignore")[:400]
                    except Exception:
                        body_err = ""
                    prov_err_code, prov_err_msg = _parse_provider_error(body_err)
                    err_cat = _classify_http_error(http_status or 500, body_err)
                except (TimeoutError, socket.timeout):
                    err_cat = "REQUEST_TIMEOUT"
                except urllib.error.URLError as ue:
                    reason_str = str(getattr(ue, "reason", ""))
                    err_cat = "REQUEST_TIMEOUT" if "timed out" in reason_str.lower() else "SERVER_ERROR"
                except json.JSONDecodeError:
                    err_cat = "INVALID_JSON"
                    val_status = "INVALID_JSON"
                except Exception:
                    err_cat = "SERVER_ERROR"

                last_error = err_cat
                _LLM_USAGE["providers"][provider]["failures"] += 1
                _LLM_USAGE["by_model"][f"{provider}:{model}"]["failures"] += 1
                if err_cat in ("MODEL_NOT_FOUND", "INCOMPATIBLE_MODEL"):
                    _DEAD_MODELS.add((provider, model))
                if err_cat == "RATE_LIMITED":
                    _CONSECUTIVE_429[provider] = _CONSECUTIVE_429.get(provider, 0) + 1
                    _LLM_USAGE["providers"][provider]["rate_limited"] += 1
                    _LLM_USAGE["providers"][provider]["circuit_breaker_trips"] += 1
                    cd = max(retry_after or 0.0, min(120.0, 15.0 * (2 ** min(3, _CONSECUTIVE_429[provider] - 1))))
                    if cd > 0:
                        _PROVIDER_COOLDOWN_UNTIL[provider] = time.monotonic() + cd
                end_t = time.monotonic()
                rem_global_after = global_deadline - end_t
                rem_prov_after = prov_deadline - end_t
                rem_eff_after = min(rem_global_after, rem_prov_after)

                immediate_429_fb = (err_cat == "RATE_LIMITED" and bool(next_provider and keys.get(next_provider)) and rem_global_after > 1.0)
                can_retry = (not immediate_429_fb) and _is_transient(err_cat) and attempt < max_retries_per_model and rem_eff_after > 0.6
                delay = _compute_backoff(attempt, retry_after, rem_eff_after) if can_retry else 0.0
                if can_retry and delay <= 0.0:
                    can_retry = False

                is_auth_fail = err_cat in ("AUTHENTICATION_FAILED", "PERMISSION_DENIED")
                switching_provider = immediate_429_fb or ((not can_retry) and (is_auth_fail or is_last_model or rem_prov_after <= 0.4))
                if switching_provider:
                    provider_done = True

                retry_dec = "retry_backoff" if can_retry else ("no_retry_permanent" if not _is_transient(err_cat) else "retries_exhausted")
                fb_trans = (f"fallback_to_{next_provider}" if (switching_provider and next_provider and rem_global_after > 0.5) else ("exhausted" if switching_provider and not next_provider else "none"))

                d = _record_diag({
                    "provider": provider, "model": model, "attempt": attempt, "http_status": http_status,
                    "error_category": err_cat, "provider_error_code": prov_err_code, "provider_error_message": prov_err_msg,
                    "duration_sec": round(end_t - t0, 3),
                    "total_elapsed_sec": round(end_t - start_t, 3),
                    "remaining_global_budget_sec": round(max(0.0, rem_global_after), 3),
                    "remaining_provider_budget_sec": round(max(0.0, rem_prov_after), 3),
                    "retry_decision": retry_dec, "fallback_transition": fb_trans,
                    "response_validation_status": val_status,
                })
                attempts_diag.append(d)

                if can_retry:
                    time.sleep(delay)
                    continue
                break

    return {"ok": False, "text": None, "parsed": None, "provider": None, "model": None, "error_category": last_error, "diagnostics": attempts_diag}


def call_llm_polish(prompt_text):
    """Backwards-compatible LLM text helper returning validated text or None."""
    res = call_llm_structured(prompt_text)
    return res["text"] if res["ok"] else None


def validate_editorial_eval_response(raw_text):
    """Strictly validate structured editorial evaluation JSON against required schema."""
    if not raw_text or not str(raw_text).strip():
        return False, None, "EMPTY_RESPONSE"
    m = re.search(r"\{.*\}", str(raw_text), flags=re.DOTALL)
    if not m:
        return False, None, "INVALID_JSON"
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return False, None, "INVALID_JSON"
    if not isinstance(obj, dict):
        return False, None, "INVALID_SCHEMA"

    req_scores = (
        "hook_engagement_0_5",
        "editorial_originality_0_5",
        "storytelling_0_5",
        "factual_consistency_0_5",
    )
    for k in req_scores:
        if k not in obj:
            return False, None, "INVALID_SCHEMA"
        v = obj[k]
        if isinstance(v, bool) or not isinstance(v, int) or v < 0 or v > 5:
            return False, None, "INVALID_SCHEMA"

    if not isinstance(obj.get("weaknesses"), list) or not all(isinstance(x, str) for x in obj["weaknesses"]):
        return False, None, "INVALID_SCHEMA"
    if not isinstance(obj.get("supporting_reasoning"), str) or not obj["supporting_reasoning"].strip():
        return False, None, "INVALID_SCHEMA"
    if obj.get("evaluation_status") != "EVALUATED":
        return False, None, "INVALID_SCHEMA"
    return True, obj, None


def _validate_preflight_json(raw_text):
    if not raw_text or not str(raw_text).strip():
        return False, None, "EMPTY_RESPONSE"
    m = re.search(r"\{.*\}", str(raw_text), flags=re.DOTALL)
    if not m:
        return False, None, "INVALID_JSON"
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return False, None, "INVALID_JSON"
    if isinstance(obj, dict) and obj.get("preflight_ok") is True and obj.get("status") == "READY":
        return True, obj, None
    return False, None, "INVALID_SCHEMA"


def run_llm_preflight(output_path=None):
    """Verify at least one configured LLM provider can complete a structured JSON request."""
    prompt = 'Return ONLY valid JSON with exact keys: {"preflight_ok": true, "status": "READY"}'
    res = call_llm_structured(prompt, validator_fn=_validate_preflight_json, timeout_sec=10.0, max_budget_sec=35.0, max_retries_per_model=2, use_cache=False)
    report = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "available": bool(res["ok"]),
        "provider": res.get("provider"),
        "model": res.get("model"),
        "error_category": res.get("error_category"),
        "diagnostics": res.get("diagnostics", []),
    }
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    return report
