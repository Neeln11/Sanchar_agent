import json
import os
import time
import urllib.request

import llm_client as lc


def run_live_diagnostics():
    out = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gemini": {"key_present": bool(os.environ.get("GEMINI_API_KEY", "").strip())},
        "groq": {"key_present": bool(os.environ.get("GROQ_API_KEY", "").strip())},
    }

    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        disc = lc._discover_gemini_models(gem_key, timeout_sec=6.0)
        out["gemini"]["eligible_discovered_models"] = disc
        with lc.patch.dict(os.environ, {"GROQ_API_KEY": ""}, clear=False) if hasattr(lc, "patch") else _NullCtx():
            pass
        # Test Gemini independently with LLM_PRIMARY_PROVIDER=gemini and empty GROQ_API_KEY copy
        saved_groq = os.environ.get("GROQ_API_KEY", "")
        try:
            os.environ["GROQ_API_KEY"] = ""
            lc.reset_llm_cache()
            res_g = lc.run_llm_preflight()
            out["gemini"]["preflight"] = res_g
        finally:
            os.environ["GROQ_API_KEY"] = saved_groq

    groq_key = os.environ.get("GROQ_API_KEY", "").strip()
    if groq_key:
        disc_q = lc._discover_groq_models(groq_key, timeout_sec=6.0)
        out["groq"]["eligible_discovered_models"] = disc_q
        saved_gem = os.environ.get("GEMINI_API_KEY", "")
        try:
            os.environ["GEMINI_API_KEY"] = ""
            lc.reset_llm_cache()
            res_q = lc.run_llm_preflight()
            out["groq"]["preflight"] = res_q
        finally:
            os.environ["GEMINI_API_KEY"] = saved_gem

    lc.reset_llm_cache()
    combined = lc.run_llm_preflight("LLM_PROVIDER_PREFLIGHT.json")
    out["combined_preflight"] = combined
    with open("LLM_LIVE_DIAGNOSTICS.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    return out


class _NullCtx:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


if __name__ == "__main__":
    run_live_diagnostics()
