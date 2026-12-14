"""
Stage 0.2 Natural Hindi Script Quality Gate, Context-Aware Pronunciation Lexicon,
Intelligent Language Simplification, and Display/Spoken Representation Separation.
"""

import json
import os
import re

import content_brain as cb
import hindi_only_policy as hop

LEXICON_PATH = os.path.join(os.path.dirname(__file__), "config", "hindi_pronunciation_lexicon.json")

_DEV_BOUNDARY_L = r"(?:^|(?<=[\s,।.!?;:\"'()\-]))"
_DEV_BOUNDARY_R = r"(?=$|[\s,।.!?;:\"'()\-])"

# Conversational Hindi simplifications (applied to display_hi & narration_hi)
_CONVERSATIONAL_SIMPLIFICATIONS = [
    (r"घरेलू एक[‑\-]?तर[फफ़]ा एयरफेयर", "देश के भीतर एक तरफ का हवाई किराया"),
    (r"विकास कार्यों को सुनिश्चित करने", "विकास कार्यों को आगे बढ़ाने"),
    (r"सुनिश्चित करने की अपील की गई", "तेजी से पूरा करने की अपील की गई"),
    (r"बहुत कम लेटेंसी में टेस्ट करें", "बहुत कम समय में जांच सकते हैं"),
    (r"बहुत कम लेटेंसी में", "बहुत कम समय में"),
    (r"कम लेटेंसी में", "कम समय में"),
    (r"प्रोडक्शन स्केल के लिए पेड टियर", "बड़े पैमाने पर उपयोग के लिए पेड योजना"),
    (r"प्रोडक्शन स्केल", "बड़े पैमाने पर उपयोग"),
    (r"फ्री टियर पर डेली टोकन और आरपीएम कैप", "मुफ्त योजना में रोजाना टोकन और प्रति मिनट अनुरोधों की सीमा तय होती है"),
    (r"फ्री प्लान में फ्री टियर पर", "मुफ्त योजना में"),
    (r"फ्री टियर", "मुफ्त योजना"),
    (r"आरपीएम कैप", "प्रति मिनट अनुरोधों की सीमा"),
    (r"पूर्ण पुनर्स्थापना से", "जंगलों को फिर से बसाने से"),
    (r"पुनर्स्थापित करने में", "फिर से तैयार करने में"),
    (r"पुनर्स्थापित करना", "फिर से तैयार करना"),
    (r"रेनफॉरेस्ट", "वर्षावन"),
    (r"रेन\s+फॉरेस्ट", "वर्षावन"),
    (r"ड्रेनेज परियोजना", "जल निकासी परियोजना"),
    (r"डेवलपमेंट अथॉरिटी", "विकास प्राधिकरण"),
    (r"एयरफेयर", "हवाई किराया"),
    (r"व्हिस्पर मॉडल्स", "व्हिस्पर मॉडल"),
    (r"वर्कफ़्लो", "काम"),
]

# Finite / auxiliary Hindi verb endings expected in complete Hindi sentences
_HINDI_VERB_ENDINGS = (
    "है", "हैं", "हूं", "हूँ", "हो",
    "था", "थी", "थे", "थीं",
    "गा", "गी", "गे",
    "हुआ", "हुई", "हुए",
    "गया", "गई", "गये", "गए",
    "रहा", "रही", "रहे",
    "सकता", "सकती", "सकते",
    "चाहिए", "चाहिये",
    "करें", "करना", "करते", "करती", "करता", "किया", "की",
    "मिला", "मिली", "मिले", "मिलता", "मिलती", "मिलते",
    "दिया", "दी", "दिए", "देता", "देती", "देते",
    "लिया", "ली", "लिए", "लेता", "लेती", "लेते",
    "बना", "बनी", "बने", "बनाएं", "बनाता", "बनाती",
    "होता", "होती", "होते", "होगा", "होगी", "होंगे",
    "बढ़ा", "बढ़ी", "बढ़े", "घटा", "घटी", "घटे",
    "रखा", "रखी", "रखे", "बताया", "दिखाया", "कहा",
    "देखें", "आज़माएं", "आजमाएं", "बचें", "रोकें", "जानें",
    "पड़ता", "पड़ती", "पड़ते", "पड़ेगा", "पड़ेगी",
    "जाता", "जाती", "जाते", "जाएगा", "जाएगी", "जाएंगे",
    "आया", "आई", "आए", "लगा", "लगी", "लगे",
    "करेगा", "करेगी", "करेंगे", "बनाएगा", "मिलेगा", "मिलेगी",
)

# Common machine-translation / broken template / grammatical error patterns
_BROKEN_PATTERNS = [
    (r"^\s*(?:पर|के|का|की|में|से|को|ने|और|तथा|या|कि)\s+", "LEADING_ORPHAN_CONJUNCTION_OR_POSTPOSITION"),
    (r"।\s*(?:की|के|का|में|से|को|पर|ने)\s+", "PREMATURE_DANDA_BEFORE_POSTPOSITION"),
    (r"।\s*(?:शामिल है|की जरूरत होती है|जरूरी है|होता है|होती है|है|हैं|था|थी|थे)[।!?]?(?:\s|$)", "PREMATURE_DANDA_BEFORE_AUXILIARY"),
    (r"[\u0900-\u097F]+,\s+(?:[0-9]+|दस|बीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे|सौ|हजार|लाख|करोड़)\s+(?:प्रतिशत|%)", "UNNATURAL_COMMA_BEFORE_METRIC"),
    (r";", "SEMICOLON_IN_SPOKEN_HINDI"),
    (r"(?:सुनिश्चित करने की अपील|सुनिश्चित करने के लिए|की सुनिश्चितता|के संदर्भ में प्रभावी ढंग से)", "MACHINE_TRANSLATION_CALQUE"),
    (_DEV_BOUNDARY_L + r"(?:अपने अपने|उनके उनके|हमारे हमारे|बहुत बहुत|और और|की की|है है|में में|को को|से से)" + _DEV_BOUNDARY_R, "DUPLICATED_ADJACENT_WORD"),
    (r"(?:योजनाएं|परियोजनाएं|रिपोर्ट्स|फाइलें|किताबें)\s+[\u0900-\u097F\s]{0,55}(?:हुआ|था|गया|रहा)(?:\s+था)?[।!?]?$", "GRAMMAR_PLURAL_FEMININE_MISMATCH"),
    (r"(?:लड़की|महिला|बहन|माता|बेटी)\s+[\u0900-\u097F\s]{0,45}(?:गया|आया|खाया|खेलता है|पढ़ता है|बोलता है)[।!?]?$", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    (r"(?:लड़का|आदमी|भाई|पिता|बेटा)\s+[\u0900-\u097F\s]{0,45}(?:गई|आई|खाई|खेलती है|पढ़ती है|बोलती है)[।!?]?$", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    (r"(?:लोग|बच्चे|किसान|छात्र|यात्री)\s+[\u0900-\u097F\s]{0,55}(?:कहता है|जाता है|करता है|बोलता है|खेलता है|मचाता है)[।!?]?$", "GRAMMAR_PLURAL_NUMBER_MISMATCH"),
    (r"https?://\S+|\S+\.(?:com|org|in|io|ai|net)(?:/\S*)?", "RAW_URL_IN_HINDI_SCRIPT"),
    (r"\.\.\.|…", "ELLIPSIS_IN_NARRATION"),
]

_NEGATION_MARKERS = ("नहीं", "बिना", "मत", "कभी नहीं", "न ", "रोक", "कम", "घट", "नकार", "अस्वीकार")


def load_pronunciation_lexicon(path=LEXICON_PATH):
    if not os.path.exists(path):
        return {"version": "0.0.0", "entries": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def simplify_to_natural_hindi(text):
    """Convert literal translation / stiff phrasing into natural conversational Hindi."""
    out = str(text or "").strip()
    for pat, rep in _CONVERSATIONAL_SIMPLIFICATIONS:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    # Collapse multiple spaces and clean punctuation spacing
    out = re.sub(r"\s+([।,!?])", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def apply_context_aware_lexicon(text, lexicon=None, mode="tts"):
    """
    Apply lexicon entries ONLY when whole-word boundary and context_restrictions match.
    mode='display': preserves standard Devanagari spellings and skips tts-only phonetic hints.
    mode='tts': applies spoken_text optimizations for IndicF5 articulation.
    """
    if lexicon is None:
        lexicon = load_pronunciation_lexicon()
    out = str(text or "")
    for entry in lexicon.get("entries", []):
        disp = entry.get("display_text", "")
        spoken = entry.get("spoken_text", "")
        if not disp or not spoken or disp == spoken:
            continue
        # Never apply phonetic-only respellings or prosodic commas to display_hi
        if mode == "display":
            if spoken.endswith(",") and spoken.rstrip(",") == disp:
                continue
            if entry.get("category") in ("indian_place_name", "personal_name", "company_and_product_name", "acronym"):
                continue
        ctx_cfg = entry.get("context_restrictions") or {}
        req_ctx = ctx_cfg.get("required_context_regex")
        if req_ctx and not re.search(req_ctx, out):
            continue
        pat = _DEV_BOUNDARY_L + re.escape(disp) + _DEV_BOUNDARY_R
        out = re.sub(pat, spoken, out)
    out = re.sub(r",{2,}", ",", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def build_script_representations(raw_script, factual_script=None, simplify=True):
    """
    Separate factual_script, display_hi, narration_hi, tts_hi, and captions_hi
    while preserving identical material meaning across all representations.
    """
    lexicon = load_pronunciation_lexicon()
    base = str(raw_script or "").strip()
    factual = str(factual_script or base).strip()
    narration = simplify_to_natural_hindi(base) if simplify else base
    display = apply_context_aware_lexicon(narration, lexicon=lexicon, mode="display")
    # Clean any tts-only comma before numbers out of display_hi
    display = re.sub(r"([\u0900-\u097F]),\s+(?=(?:[0-9]+|दस|बीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे)\s+(?:प्रतिशत|%))", r"\1 ", display)
    tts_pre = apply_context_aware_lexicon(narration, lexicon=lexicon, mode="tts")
    tts = cb.sanitize_tts_hindi(tts_pre)
    captions = display
    return {
        "factual_script": factual,
        "display_hi": display,
        "narration_hi": narration,
        "tts_hi": tts,
        "captions_hi": captions,
    }


def split_hindi_sentences(text):
    parts = [p.strip() for p in re.split(r"(?<=[।!?])\s+", str(text or "").strip()) if p.strip()]
    return parts


def _sentence_has_finite_verb(sent):
    s = re.sub(r"[।!?.,\"'()]+$", "", str(sent or "").strip())
    words = s.split()
    if len(words) < 3:
        return False
    tail = words[-3:]
    for w in tail:
        if w in _HINDI_VERB_ENDINGS:
            return True
    # Also allow compound verb endings like सकता है, रही हैं, किया गया
    last_two = " ".join(words[-2:])
    if any(last_two.endswith(v) for v in _HINDI_VERB_ENDINGS):
        return True
    return False


def _extract_numbers_simple(text):
    nums = set(re.findall(r"\d+(?:\.\d+)?", str(text or "")))
    # Also detect key Hindi number words so number swaps like 32 vs 36 or 40 vs 50 are caught
    hi_nums = {
        "चालीस": "40", "छप्पन": "56", "बत्तीस": "32", "छत्तीस": "36",
        "बयालीस": "42", "अस्सी": "80", "पचास": "50", "साठ": "60",
        "तीस": "30", "बीस": "20", "सत्तर": "70", "नब्बे": "90",
        "दस": "10", "सौ": "100", "इकतीस": "31", "पंद्रह": "15",
    }
    for hw, dv in hi_nums.items():
        if re.search(_DEV_BOUNDARY_L + hw + _DEV_BOUNDARY_R, str(text or "")):
            nums.add(dv)
    return nums


def verify_semantic_preservation(source_text, target_text, required_entities=None):
    """Verify numbers, negation cues, and required proper entities are preserved."""
    issues = []
    src_nums = _extract_numbers_simple(source_text)
    tgt_nums = _extract_numbers_simple(target_text)
    if src_nums != tgt_nums:
        missing = sorted(src_nums - tgt_nums)
        extra = sorted(tgt_nums - src_nums)
        if missing or extra:
            issues.append(f"NUMERICAL_MISMATCH:missing={missing},extra={extra}")

    src_neg = any(m in str(source_text or "") for m in ("नहीं", "बिना", "मत")) or bool(re.search(_DEV_BOUNDARY_L + "न" + _DEV_BOUNDARY_R, str(source_text or "")))
    tgt_neg = any(m in str(target_text or "") for m in ("नहीं", "बिना", "मत")) or bool(re.search(_DEV_BOUNDARY_L + "न" + _DEV_BOUNDARY_R, str(target_text or "")))
    if src_neg != tgt_neg:
        issues.append("NEGATION_POLARITY_CHANGED")

    for ent in (required_entities or []):
        if ent and ent not in str(target_text or ""):
            issues.append(f"MISSING_ENTITY:{ent}")

    return {"preserved": len(issues) == 0, "issues": issues}


def evaluate_hindi_script_quality(
    script_text,
    evidence_text="",
    required_entities=None,
    title="",
    cta="",
    allow_llm_eval=False,
):
    """
    Unified Natural Hindi Script Quality Gate (runs BEFORE TTS).
    Evaluates grammar, complete sentences, punctuation, transitions, repetition,
    machine-translation artifacts, spoken naturalness, and factual preservation.
    """
    text = str(script_text or "").strip()
    defects = []
    warnings = []

    if not text or len(text.split()) < 6:
        defects.append("SCRIPT_TOO_SHORT_OR_EMPTY")
        return {
            "passed": False,
            "score": 0,
            "defects": defects,
            "warnings": warnings,
            "devanagari_ratio": 0.0,
            "sentence_count": 0,
            "llm_used": False,
        }

    # 1. Devanagari ratio & Hindi-only policy check (never sufficient alone!)
    dev_ratio = hop.devanagari_letter_ratio(text)
    policy_res = hop.validate_hindi_only_payload({
        "narration": text,
        "title": title,
        "cta": cta,
    })
    if not policy_res["passed"]:
        defects.extend([f"HINDI_ONLY_POLICY:{v}" for v in policy_res["violations"]])

    # 2. Global broken / machine-translation / grammar / punctuation checks
    for pat, code in _BROKEN_PATTERNS:
        if re.search(pat, text):
            defects.append(code)

    # 3. Sentence-level completeness, punctuation, and repetition
    sents = split_hindi_sentences(text)
    if not sents:
        defects.append("NO_VALID_SENTENCES")
    seen_norms = set()
    for idx, sent in enumerate(sents):
        if not sent.endswith(("।", "?", "!")):
            defects.append(f"MISSING_TERMINAL_PUNCTUATION:sent_{idx}")
        for pat, code in _BROKEN_PATTERNS:
            if re.search(pat, sent) and code not in defects:
                defects.append(f"{code}:sent_{idx}")
        if not _sentence_has_finite_verb(sent):
            defects.append(f"INCOMPLETE_OR_VERBLESS_SENTENCE:sent_{idx}")
        # Adjacent duplicate words inside sentence
        words = [re.sub(r"[।,!?\"'()]+", "", w) for w in sent.split()]
        words = [w for w in words if w]
        for wi in range(len(words) - 1):
            if words[wi] == words[wi + 1] and len(words[wi]) >= 2:
                if f"DUPLICATED_WORD:{words[wi]}" not in defects:
                    defects.append(f"DUPLICATED_WORD:{words[wi]}")
        norm_s = " ".join(words)
        if norm_s in seen_norms:
            defects.append(f"DUPLICATED_SENTENCE:sent_{idx}")
        seen_norms.add(norm_s)

    # 4. Semantic preservation vs evidence / required entities
    if evidence_text or required_entities:
        sem = verify_semantic_preservation(
            evidence_text or text,
            text,
            required_entities=required_entities,
        )
        if not sem["preserved"]:
            defects.extend(sem["issues"])

    # 5. Optional free-tier LLM linguistic fluency check (never relaxes deterministic failures)
    llm_used = False
    llm_note = "DETERMINISTIC_ONLY"
    if allow_llm_eval and not defects:
        try:
            import llm_manager
            prompt = (
                "Evaluate if this Hindi YouTube narration sounds like a fluent human Hindi speaker. "
                "Check grammar, gender/number agreement, tense, punctuation, literal translation artifacts, "
                "and natural spoken flow. Reply ONLY JSON: {\"natural\": true/false, \"reason\": \"...\"}.\n\n"
                f"SCRIPT: {text}"
            )
            res = llm_manager.call_llm_json(prompt, task_type="hindi_quality_gate", max_tokens=160)
            if isinstance(res, dict):
                llm_used = True
                if res.get("natural") is False:
                    defects.append(f"LLM_FLUENCY_REJECTED:{res.get('reason', 'UNNATURAL')}")
                llm_note = str(res.get("reason", "OK"))
        except Exception as e:
            warnings.append(f"LLM_SKIPPED:{e}")

    # Deduplicate defects preserving order
    dedup_defects = list(dict.fromkeys(defects))
    score = max(0, 100 - len(dedup_defects) * 20)
    return {
        "passed": len(dedup_defects) == 0,
        "score": score,
        "defects": dedup_defects,
        "warnings": warnings,
        "devanagari_ratio": dev_ratio,
        "sentence_count": len(sents),
        "llm_used": llm_used,
        "llm_note": llm_note,
    }
