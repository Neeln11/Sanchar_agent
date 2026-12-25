"""
Stage 1.1.1 Feedback-Guided Script Revision Controller.

NOT reinforcement learning — deterministic, bounded, gate-driven script repair loop:
1. Classify every gate defect as repairable or non-repairable using structured schema:
   error_code, affected_sentence_id, affected_claim_id, expected_concept,
   observed_text, evidence_reference, repair_instruction, repairable, severity.
2. Apply safe deterministic fixes first (numeric normalization, Unicode cleanup, punctuation).
3. Allow at most MAX_REVISIONS = 2 LLM-assisted revisions consuming ONLY structured feedback
   and minimal evidence (never repeating an identical blind generation prompt).
4. Revalidate the complete revised script through ALL mandatory gates after every revision.
5. Never bypass any gate, never substitute hardcoded fixtures, never mark a provider
   unhealthy solely because a generated script failed a content gate.
"""

import datetime
import json
import os
import re

import hindi_language_gate as hlg
import hindi_numeric_normalizer as hnn
import stage1_agents as s1

MAX_REVISIONS = 2

_NON_REPAIRABLE_CODES = {
    "MISSING_RELIABLE_EVIDENCE",
    "UNSAFE_TOPIC",
    "UNRESOLVED_CONTRADICTION",
    "COPYRIGHT_RESTRICTION",
    "SOURCE_ACCESS_RESTRICTED",
    "UNSUPPORTED_MATERIAL_CLAIM",
}


def build_structured_errors(defects, title_hi="", all_beats=None, evidence_text="", duration_sec=None):
    """Convert raw gate defect strings into actionable structured feedback objects."""
    beats = list(all_beats or [])
    errors = []
    for d in (defects or []):
        ds = str(d)
        sent_id = None
        m_s = re.search(r"sent_(\d+)", ds)
        if m_s:
            sent_id = int(m_s.group(1))
        obs_txt = beats[sent_id] if (sent_id is not None and sent_id < len(beats)) else ""

        if ds.startswith("BOUNDARY["):
            m_b = re.match(r"BOUNDARY\[([^\]]+)\]:(.+)", ds)
            b_name = m_b.group(1) if m_b else "unknown"
            b_rule = m_b.group(2) if m_b else ds
            err_code = f"BOUNDARY_FAILED:{b_name}"
            exp_concept = f"Boundary '{b_name}' must pass rule '{b_rule}'"
            instr = f"Fix rule '{b_rule}' affecting transformation boundary '{b_name}' while preserving all facts, numbers, and Hindi-only purity."
            repairable = ("UNCLASSIFIED" not in b_rule)
            sev = "CRITICAL" if not repairable else "HIGH"
        elif ds.startswith("DURATION_OUT_OF_WINDOW"):
            err_code = "DURATION_OUT_OF_WINDOW"
            if duration_sec and duration_sec > 49.0:
                instr = f"Shorten narration slightly to 105-135 Hindi words (~33-44s) without dropping key facts, qualifiers, or numbers. Current estimate: {duration_sec}s."
            else:
                instr = f"Expand narration concisely to 105-135 Hindi words (~33-44s) using ONLY facts from the evidence. Current estimate: {duration_sec}s."
            exp_concept = "33-44 seconds spoken Hindi (105-135 words)"
            repairable = True
            sev = "HIGH"
        elif ds.startswith("INCOMPLETE_TITLE_COVERAGE"):
            err_code = "TITLE_CONCEPT_MISSING"
            exp_concept = ds
            instr = f"Ensure every key concept/condition asked in title '{title_hi}' is explicitly answered in body_beats using evidence-supported Hindi words."
            repairable = True
            sev = "HIGH"
        elif ds.startswith("REPEATED_") or ds.startswith("ECHO_PHRASE") or ds.startswith("DUPLICATED_"):
            err_code = "REPETITIVE_WORDING"
            exp_concept = "No repeated 4-word phrases or duplicated adjacent words"
            instr = f"Rephrase the repeated phrase ({ds}) using natural Hindi pronouns (यह, वे, इस खोज, ये जीव) or concise wording without removing facts or numbers."
            repairable = True
            sev = "MEDIUM"
        elif "INCOMPLETE_OR_VERBLESS_SENTENCE" in ds or "MISSING_TERMINAL_PUNCTUATION" in ds:
            err_code = "INCOMPLETE_SENTENCE"
            exp_concept = "Complete Hindi sentence with finite verb ending in । or ?"
            instr = f"Complete sentence sent_{sent_id} with a natural Hindi finite verb and end with '।'."
            repairable = True
            sev = "HIGH"
        elif "GRAMMAR_" in ds:
            err_code = "GRAMMAR_MISMATCH"
            exp_concept = "Grammatically correct Hindi gender/number agreement"
            instr = f"Fix Hindi grammatical agreement for defect: {ds}."
            repairable = True
            sev = "HIGH"
        elif "RAW_URL" in ds or "ELLIPSIS" in ds or "SEMICOLON" in ds:
            err_code = "FORMATTING_LEAK"
            exp_concept = "Clean spoken Devanagari Hindi without URLs, semicolons, or ellipses"
            instr = f"Remove formatting artifact ({ds}) and rewrite as clean spoken Hindi."
            repairable = True
            sev = "HIGH"
        elif any(code in ds for code in _NON_REPAIRABLE_CODES):
            err_code = ds.split(":")[0]
            exp_concept = "Verified safe evidence-grounded claim"
            instr = "Non-repairable defect — abort and do not fabricate missing evidence."
            repairable = False
            sev = "CRITICAL"
        else:
            err_code = ds.split(":")[0] if ":" in ds else ds
            exp_concept = "Pass mandatory Hindi script quality gate"
            instr = f"Fix script defect: {ds} while preserving all evidence, numbers, and qualifiers."
            repairable = True
            sev = "MEDIUM"

        errors.append({
            "error_code": err_code,
            "affected_sentence_id": sent_id,
            "affected_claim_id": None,
            "expected_concept": exp_concept,
            "observed_text": obs_txt[:160],
            "evidence_reference": str(evidence_text or "")[:180],
            "repair_instruction": instr,
            "repairable": repairable,
            "severity": sev,
        })
    return errors


def apply_deterministic_fixes(raw_script_obj):
    """Apply safe meaning-preserving deterministic fixes before invoking an LLM revision."""
    obj = dict(raw_script_obj or {})
    title_hi = hnn.normalize_unicode_text(str(obj.get("title_hi") or "").strip(), preserve_zwnj_for_display=True)
    title_hi = title_hi.replace("…", "").replace("...", "").replace(";", "।")
    obj["title_hi"] = title_hi

    hooks = []
    for hk in (obj.get("candidate_hooks") or []):
        if isinstance(hk, dict):
            h_txt = hnn.normalize_hindi_numbers_for_tts(str(hk.get("hi") or "").strip(), preserve_display_shaping=True)
            h_txt = h_txt.replace("…", "").replace("...", "").replace(";", "।")
            if h_txt and h_txt[-1] not in "।!?":
                h_txt += "।"
            nhk = dict(hk)
            nhk["hi"] = h_txt
            hooks.append(nhk)
    obj["candidate_hooks"] = hooks

    beats = []
    for b in (obj.get("body_beats") or []):
        bt = hnn.normalize_hindi_numbers_for_tts(str(b or "").strip(), preserve_display_shaping=True)
        bt = bt.replace("…", "").replace("...", "").replace(";", "।")
        if bt and bt[-1] not in "।!?":
            bt += "।"
        if bt:
            beats.append(bt)
    obj["body_beats"] = beats
    return obj


def evaluate_script_candidate(raw_obj, evidence_text="", min_dur=29.5, max_dur=49.0):
    """Run deterministic normalization + ALL mandatory Hindi script gates, returning structured result."""
    obj = apply_deterministic_fixes(raw_obj)
    title_hi = obj.get("title_hi", "")
    hooks = obj.get("candidate_hooks", [])
    beats = obj.get("body_beats", [])
    if not title_hi or len(hooks) < 5 or len(beats) < 4:
        errs = build_structured_errors(["SCHEMA_INCOMPLETE"], title_hi=title_hi, all_beats=beats, evidence_text=evidence_text)
        return {"passed": False, "obj": obj, "errors": errs, "defects": ["SCHEMA_INCOMPLETE"], "est_duration_sec": 0.0}

    try:
        best_hook, _ = s1.generate_candidate_hooks(title_hi, hooks)
    except Exception as e:
        errs = build_structured_errors([f"HOOK_REJECTED:{e}"], title_hi=title_hi, all_beats=beats, evidence_text=evidence_text)
        return {"passed": False, "obj": obj, "errors": errs, "defects": [f"HOOK_REJECTED:{e}"], "est_duration_sec": 0.0}

    all_beats = [best_hook["hi"]] + beats
    full_raw = " ".join(all_beats)
    est_dur = hlg.estimate_hindi_narration_duration(full_raw)
    defects = []
    if est_dur < min_dur or est_dur > max_dur:
        defects.append(f"DURATION_OUT_OF_WINDOW:{est_dur}s_words={len(full_raw.split())}")
    lg = hlg.evaluate_hindi_script_quality(full_raw, evidence_text=evidence_text, title=title_hi, allow_llm_eval=False)
    if not lg["passed"]:
        defects.extend(lg.get("defects", []))
    b_res = hlg.validate_all_transformation_boundaries(full_raw, factual_script=evidence_text, simplify=True)
    if not b_res["passed"]:
        b_list = b_res.get("boundaries") or []
        failed_b = [b for b in b_list if isinstance(b, dict) and not b.get("passed", True)]
        if failed_b:
            for b in failed_b:
                st = b.get("stage", "unnamed_boundary")
                b_defs = b.get("defects") or ["UNSPECIFIED_BOUNDARY_FAILURE"]
                for bd in b_defs:
                    defects.append(f"BOUNDARY[{st}]:{bd}")
        elif not b_res.get("idempotent", True):
            defects.append("BOUNDARY[idempotency]:TRANSFORMATION_NOT_IDEMPOTENT")
        else:
            defects.append("BOUNDARY[unknown]:UNCLASSIFIED_FAIL_CLOSED")

    errors = build_structured_errors(defects, title_hi=title_hi, all_beats=all_beats, evidence_text=evidence_text, duration_sec=est_dur)
    return {
        "passed": len(defects) == 0,
        "obj": obj,
        "best_hook": best_hook,
        "all_beats": all_beats,
        "est_duration_sec": est_dur,
        "boundary_validation": b_res.get("boundaries", {}),
        "defects": defects,
        "errors": errors,
    }


def build_revision_prompt(draft_obj, structured_errors, evidence_text):
    """Build a compact targeted revision prompt consuming ONLY structured errors + required evidence."""
    err_json = json.dumps(structured_errors[:6], ensure_ascii=False, indent=2)
    draft_json = json.dumps(draft_obj, ensure_ascii=False, indent=2)
    return (
        "Revise ONLY the problematic parts of the Hindi Shorts JSON below to fix EVERY listed validation error.\n"
        "Preserve all factual accuracy, qualifiers, numbers (in Hindi words), and JSON schema "
        "(keys: title_hi, candidate_hooks [5 objects with hook_type and hi], body_beats [5-6 Hindi sentences]).\n"
        "Target 105 to 135 total Hindi words (~33-44s). NEVER repeat a 4-word phrase across sentences. Return ONLY valid JSON.\n\n"
        f"VALIDATION_ERRORS:\n{err_json}\n\n"
        f"CURRENT_DRAFT:\n{draft_json}\n\n"
        f"VERIFIED_EVIDENCE:\n{str(evidence_text)[:600]}"
    )


def _extract_json_obj(raw_text):
    if isinstance(raw_text, dict):
        return raw_text
    m = re.search(r"\{.*\}", str(raw_text or ""), flags=re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def run_feedback_guided_generation(
    initial_prompt,
    evidence_text,
    call_fn,
    max_revisions=MAX_REVISIONS,
    episode_id="unknown",
):
    """
    Bounded feedback-guided generation & revision loop:
    - call_fn(prompt_text) -> raw JSON string or dict (or raises on quota/HTTP failure)
    - Returns dict with passed, result, revisions, execution_log, terminal_reason.
    - Never bypasses gates. Never marks provider unhealthy on content-gate rejection.
    """
    log = {
        "episode_id": episode_id,
        "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "attempts": [],
        "max_revisions": max_revisions,
        "passed": False,
        "terminal_reason": None,
    }

    prompt = initial_prompt
    last_eval = None
    for step in range(0, max_revisions + 1):
        try:
            raw_resp = call_fn(prompt)
        except Exception as e:
            log["attempts"].append({"step": step, "kind": "initial" if step == 0 else "revision", "provider_error": str(e)[:200]})
            log["terminal_reason"] = f"PROVIDER_ERROR:{str(e)[:120]}"
            return {"passed": False, "result": None, "execution_log": log, "terminal_reason": log["terminal_reason"]}

        draft = _extract_json_obj(raw_resp)
        if draft is None:
            errs = build_structured_errors(["INVALID_JSON"], evidence_text=evidence_text)
            log["attempts"].append({"step": step, "kind": "initial" if step == 0 else "revision", "errors": errs})
            if step == max_revisions:
                log["terminal_reason"] = "REVISION_LIMIT_EXHAUSTED_INVALID_JSON"
                return {"passed": False, "result": None, "execution_log": log, "terminal_reason": log["terminal_reason"]}
            prompt = initial_prompt + "\n\nCRITICAL: Return ONLY valid JSON with no markdown or prose."
            continue

        ev = evaluate_script_candidate(draft, evidence_text=evidence_text)
        last_eval = ev
        log["attempts"].append({
            "step": step,
            "kind": "initial" if step == 0 else "revision",
            "passed": ev["passed"],
            "est_duration_sec": ev["est_duration_sec"],
            "defects": ev["defects"],
            "errors": ev["errors"],
        })
        if ev["passed"]:
            log["passed"] = True
            log["terminal_reason"] = "PASSED_FIRST_ATTEMPT" if step == 0 else f"PASSED_AFTER_REVISION_{step}"
            return {"passed": True, "result": ev, "execution_log": log, "terminal_reason": log["terminal_reason"]}

        if any(not e["repairable"] for e in ev["errors"]):
            log["terminal_reason"] = "NON_REPAIRABLE_DEFECT"
            return {"passed": False, "result": ev, "execution_log": log, "terminal_reason": log["terminal_reason"]}

        if step < max_revisions:
            prompt = build_revision_prompt(ev["obj"], ev["errors"], evidence_text)

    log["terminal_reason"] = "REVISION_LIMIT_EXHAUSTED"
    return {"passed": False, "result": last_eval, "execution_log": log, "terminal_reason": log["terminal_reason"]}
