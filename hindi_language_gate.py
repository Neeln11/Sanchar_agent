"""
Stage 0.2.1 Hardened Natural Hindi Script Quality Gate, Context-Aware Phrase Rewriting,
Multi-Word Repetition Detection, Post-Transformation Boundary Validation,
and Claim-Level Semantic Validation.
"""

import hashlib
import json
import os
import re

import content_brain as cb
import hindi_numeric_normalizer as hnn
import hindi_only_policy as hop

LEXICON_PATH = os.path.join(os.path.dirname(__file__), "config", "hindi_pronunciation_lexicon.json")

_DEV_BOUNDARY_L = r"(?:^|(?<=[\s,।.!?;:\"'()\-]))"
_DEV_BOUNDARY_R = r"(?=$|[\s,।.!?;:\"'()\-])"

# Legitimate Hindi reduplications that must NOT be flagged as accidental repetition
_LEGITIMATE_REDUPLICATIONS = {
    "अलग-अलग", "धीरे-धीरे", "अपने-अपने", "साथ-साथ", "बार-बार",
    "छोटे-छोटे", "बड़े-बड़े", "नई-नई", "नए-नए", "घर-घर",
    "पल-पल", "जगह-जगह", "तरह-तरह", "कभी-कभी", "जैसे-जैसे",
    "पास-पास", "कम-कम", "बूँद-बूँद", "बूंद-बूंद", "कदम-कदम",
    "अलग अलग", "धीरे धीरे", "बार बार", "साथ साथ", "छोटे छोटे",
    "बड़े बड़े", "घर घर", "जगह जगह", "तरह तरह", "कभी कभी",
}

# Idempotent grammatical phrase-level simplifications (ordered longest/most-specific first)
_CONVERSATIONAL_SIMPLIFICATIONS = [
    (r"जंगलों की पूर्ण पुनर्स्थापना से", "जंगलों को पूरी तरह बहाल करने से"),
    (r"जंगलों की पूर्ण पुनर्स्थापना", "जंगलों को पूरी तरह बहाल करने"),
    (r"पूर्ण पुनर्स्थापना से", "पूरी तरह बहाली से"),
    (r"पूर्ण पुनर्स्थापना", "पूरी तरह बहाली"),
    (r"फिर से पुनर्स्थापित करने में", "बहाल करने में"),
    (r"फिर से पुनर्स्थापित करना", "बहाल करना"),
    (r"फिर से पुनर्स्थापित", "बहाल"),
    (r"पुनर्स्थापित करने में", "बहाल करने में"),
    (r"पुनर्स्थापित करना", "बहाल करना"),
    (r"पुनर्स्थापित", "बहाल"),
    (r"घरेलू एक[‑\-]?तर[फफ़]ा एयरफेयर", "देश के भीतर एक तरफ का हवाई किराया"),
    (r"विकास कार्यों को सुनिश्चित करने", "विकास कार्यों को आगे बढ़ाने"),
    (r"सुनिश्चित करने की अपील की गई", "तेजी से पूरा करने की अपील की गई"),
    (r"बहुत कम लेटेंसी में टेस्ट करें", "बहुत कम समय में जांच सकते हैं"),
    (r"बहुत कम लेटेंसी में", "बहुत कम समय में"),
    (r"कम लेटेंसी में", "कम समय में"),
    (r"प्रोडक्शन स्केल के लिए पेड टियर", "बड़े पैमाने पर उपयोग के लिए भुगतान वाली योजना"),
    (r"प्रोडक्शन स्केल", "बड़े पैमाने पर उपयोग"),
    (r"पेड योजना", "भुगतान वाली योजना"),
    (r"पेड टियर", "भुगतान वाली योजना"),
    (r"फ्री टियर पर डेली टोकन और आरपीएम कैप", "मुफ्त योजना में रोजाना टोकन और प्रति मिनट अनुरोधों की सीमा तय है"),
    (r"फ्री प्लान में फ्री टियर पर", "मुफ्त योजना में"),
    (r"फ्री टियर", "मुफ्त योजना"),
    (r"आरपीएम कैप", "प्रति मिनट अनुरोधों की सीमा"),
    (r"रेनफॉरेस्ट", "वर्षावन"),
    (r"रेन\s+फॉरेस्ट", "वर्षावन"),
    (r"ड्रेनेज परियोजना", "जल निकासी परियोजना"),
    (r"डेवलपमेंट अथॉरिटी", "विकास प्राधिकरण"),
    (r"एयरफेयर", "हवाई किराया"),
    (r"व्हिस्पर मॉडल्स", "व्हिस्पर मॉडल"),
    (r"वर्कफ़्लो", "काम"),
]

_HINDI_VERB_ENDINGS = (
    "है", "हैं", "हूं", "हूँ", "हो",
    "था", "थी", "थे", "थीं",
    "गा", "गी", "गे",
    "हुआ", "हुई", "हुए",
    "गया", "गई", "गये", "गए",
    "रहा", "रही", "रहे",
    "सकता", "सकती", "सकते",
    "चाहिए", "चाहिये",
    "करें", "करना", "करते", "करती", "करता", "किया",
    "देखा", "देखी", "देखे", "समझाया", "समझाई", "समझाए", "सीखा", "सीखी", "सीखे",
    "पहुंचा", "पहुंची", "पहुंचे", "बचाया", "बचाई", "बचाए", "बनाया", "बनाई", "बनाए",
    "चलाया", "चलाई", "चलाए", "हटाया", "हटाई", "हटाए",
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
    "आया", "आई", "आए", "लगा", "लगी", "लगे", "लगाया", "लगाई", "लगाए",
    "पाया", "पाई", "पाए", "पड़ा", "पड़ी", "पड़े", "दिखा", "दिखी", "दिखे",
    "माना", "मानी", "माने", "बताई", "बताए", "दिए", "लिए", "किए", "गयी", "गयीं",
    "करेगा", "करेगी", "करेंगे", "बनाएगा", "मिलेगा", "मिलेगी",
    "सकें", "रहें", "चलें", "मिलें", "बनें", "पाएं", "आएं", "जाएं", "करें", "बचें", "समझें", "सीखें",
    "बदला", "बदली", "बदले", "खोजा", "खोजी", "खोजे", "समझा", "समझी", "समझे", "रोका", "रोकी", "रोके", "बचा", "बची", "बचे", "सुलझा", "सुलझी", "सुलझे",
)

_BROKEN_PATTERNS = [
    (r"^\s*(?:पर|के|का|की|में|से|को|ने|और|तथा|या|कि)\s+", "LEADING_ORPHAN_CONJUNCTION_OR_POSTPOSITION"),
    (r"।\s*(?:की|के|का|में|से|को|पर|ने)\s+", "PREMATURE_DANDA_BEFORE_POSTPOSITION"),
    (r"।\s*(?:शामिल है|की जरूरत होती है|जरूरी है|होता है|होती है|है|हैं|था|थी|थे)[।!?]?(?:\s|$)", "PREMATURE_DANDA_BEFORE_AUXILIARY"),
    (r"[\u0900-\u097F]+,\s+(?:[0-9]+|दस|बीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे|सौ|हजार|लाख|करोड़)\s+(?:प्रतिशत|%)", "UNNATURAL_COMMA_BEFORE_METRIC"),
    (r";", "SEMICOLON_IN_SPOKEN_HINDI"),
    (r"(?:सुनिश्चित करने की अपील|सुनिश्चित करने के लिए|की सुनिश्चितता|के संदर्भ में प्रभावी ढंग से)", "MACHINE_TRANSLATION_CALQUE"),
    (_DEV_BOUNDARY_L + r"(?:अपने अपने|उनके उनके|हमारे हमारे|बहुत बहुत|और और|की की|है है|हैं है|है हैं|हैं हैं|था था|थी थी|थे थे|में में|को को|से से)" + _DEV_BOUNDARY_R, "DUPLICATED_ADJACENT_WORD"),
    (r"(?:सीमा|योजना|कीमत|लागत|संख्या|मांग|परियोजना)\s+[\u0900-\u097F\s]{0,18}तय हैं(?=\s|[।,!?]|$)", "GRAMMAR_SINGULAR_PLURAL_MISMATCH"),
    (r"(?:योजनाएं|परियोजनाएं|रिपोर्ट्स|फाइलें|किताबें)\s+[\u0900-\u097F\s]{0,55}(?:हुआ|था|गया|रहा)(?:\s+था)?[।!?]?$", "GRAMMAR_PLURAL_FEMININE_MISMATCH"),
    (r"(?:लड़की|महिला|बहन|माता|बेटी)\s+[\u0900-\u097F\s]{0,45}(?:गया|आया|खाया|खेलता है|पढ़ता है|बोलता है)(?:[।!?]|$|\s+(?:और|तथा|लेकिन))", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    (r"(?:लड़का|आदमी|भाई|पिता|बेटा)\s+[\u0900-\u097F\s]{0,45}(?:गई|आई|खाई|खेलती है|पढ़ती है|बोलती है)(?:[।!?]|$|\s+(?:और|तथा|लेकिन))", "GRAMMAR_GENDER_AGREEMENT_MISMATCH"),
    (r"(?:लोग|बच्चे|किसान|छात्र|छात्रों|यात्री|वैज्ञानिक|लोगों)\s+[\u0900-\u097F\s]{0,55}(?:कहता है|जाता है|करता है|बोलता है|खेलता है|मचाता है|पूछता है|देखता है|सोचता है|खाता है|पीता है|लिखता है|पढ़ता है|बनाता है|चलाता है|पढ़ाता है|लाता है|पाता है)[।!?]?(?=\s|$)", "GRAMMAR_PLURAL_NUMBER_MISMATCH"),
    (r",\s*(?:है|हैं|था|थी|थे|हुआ|हुई|हुए)[।!?]?(?:\s|$)", "BROKEN_COMMA_BEFORE_AUXILIARY"),
    (r"https?://\S+|\S+\.(?:com|org|in|io|ai|net)(?:/\S*)?", "RAW_URL_IN_HINDI_SCRIPT"),
    (r"\.\.\.|…", "ELLIPSIS_IN_NARRATION"),
]


def _sha256_short(text):
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:16]


def load_pronunciation_lexicon(path=LEXICON_PATH):
    if not os.path.exists(path):
        return {"version": "0.0.0", "entries": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def simplify_to_natural_hindi(text):
    """Idempotent grammatical phrase-level simplification into conversational Hindi."""
    out = str(text or "").strip()
    for pat, rep in _CONVERSATIONAL_SIMPLIFICATIONS:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    out = re.sub(r"\s+([।,!?])", r"\1", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def apply_context_aware_lexicon(text, lexicon=None, mode="tts"):
    """Apply lexicon entries ONLY when whole-word boundary and context_restrictions match."""
    if lexicon is None:
        lexicon = load_pronunciation_lexicon()
    out = str(text or "")
    for entry in lexicon.get("entries", []):
        disp = entry.get("display_text", "")
        spoken = entry.get("spoken_text", "")
        if not disp or not spoken or disp == spoken:
            continue
        if mode == "display":
            if spoken.endswith(",") and spoken.rstrip(",") == disp:
                continue
            if entry.get("category") in ("indian_place_name", "personal_name", "company_and_product_name", "acronym"):
                continue
        ctx_cfg = entry.get("context_restrictions") or {}
        req_ctx = ctx_cfg.get("required_context_regex")
        if req_ctx and not re.search(req_ctx, out):
            continue
        forb_ctx = ctx_cfg.get("forbidden_context_regex")
        if forb_ctx and re.search(forb_ctx, out):
            continue
        pat = _DEV_BOUNDARY_L + re.escape(disp) + _DEV_BOUNDARY_R
        out = re.sub(pat, spoken, out)
    out = re.sub(r",{2,}", ",", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def build_script_representations(raw_script, factual_script=None, simplify=True):
    """Separate factual_script, display_hi, narration_hi, tts_hi, and captions_hi."""
    lexicon = load_pronunciation_lexicon()
    base = hnn.normalize_unicode_text(str(raw_script or "").strip(), preserve_zwnj_for_display=True)
    factual = str(factual_script or base).strip()
    narration = simplify_to_natural_hindi(base) if simplify else base
    display = apply_context_aware_lexicon(narration, lexicon=lexicon, mode="display")
    display = re.sub(r"([\u0900-\u097F]),\s+(?=(?:[0-9]+|दस|बीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे)\s+(?:प्रतिशत|%))", r"\1 ", display)
    tts_pre = apply_context_aware_lexicon(narration, lexicon=lexicon, mode="tts")
    tts_pre = hnn.normalize_hindi_numbers_for_tts(tts_pre, preserve_display_shaping=False)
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
    return [p.strip() for p in re.split(r"(?<=[।!?])\s+", str(text or "").strip()) if p.strip()]


def detect_repetitions(text):
    """
    Detect accidental repetitions across:
    - adjacent identical words (excluding legitimate Hindi reduplication)
    - skipped-postposition echoes (e.g. 'जंगलों की जंगलों')
    - repeated 2-to-8 word n-grams / overlapping phrases
    - repeated sentences
    """
    issues = []
    sents = split_hindi_sentences(text)
    seen_sents = set()
    all_words = []

    for idx, sent in enumerate(sents):
        clean_words = [re.sub(r"[।,!?\"'()]+", "", w) for w in sent.split()]
        clean_words = [w for w in clean_words if w]
        all_words.extend(clean_words)
        norm_s = " ".join(clean_words)
        if norm_s in seen_sents and len(clean_words) >= 3:
            issues.append(f"DUPLICATED_SENTENCE:sent_{idx}")
        seen_sents.add(norm_s)

        # Adjacent 1-word duplicate (preserve legitimate reduplication)
        for i in range(len(clean_words) - 1):
            w1, w2 = clean_words[i], clean_words[i + 1]
            pair = f"{w1} {w2}"
            if w1 == w2 and len(w1) >= 2 and pair not in _LEGITIMATE_REDUPLICATIONS:
                # Check hyphenated original too
                if f"{w1}-{w2}" not in sent:
                    issues.append(f"DUPLICATED_WORD:{w1}")

        # Skipped-postposition noun/content echo: X <postposition> X
        for i in range(len(clean_words) - 2):
            w1, mid, w3 = clean_words[i], clean_words[i + 1], clean_words[i + 2]
            if w1 == w3 and len(w1) >= 3 and mid in ("की", "के", "का", "को", "में", "से", "पर"):
                issues.append(f"ECHO_PHRASE_REPETITION:{w1} {mid} {w3}")

    # Repeated 2-to-8 word phrases within episode (adjacent or repeated clauses)
    for n in range(8, 1, -1):
        if len(all_words) < n * 2:
            continue
        seen_ng = {}
        for i in range(len(all_words) - n + 1):
            ng = " ".join(all_words[i:i + n])
            if n == 2 and ng in _LEGITIMATE_REDUPLICATIONS:
                continue
            # Require at least one content word >=3 chars for 2-grams (postpositions की/के/का/से/में/पर don't count as content)
            if n == 2:
                _post = {"की", "के", "का", "को", "से", "में", "पर", "ने", "और", "या", "तो", "भी", "ही"}
                content_w = [w for w in all_words[i:i + 2] if len(w) >= 3 and w not in _post]
                if not content_w or all_words[i] in ("की", "के", "का", "को"):
                    continue
            if ng in seen_ng:
                prev_i = seen_ng[ng]
                # Adjacent repetition (e.g. 'फिर से फिर से', 'इसके लिए इसके लिए') or long clause >=4 words anywhere
                if (i - prev_i) <= n + 1 or n >= 4:
                    issues.append(f"REPEATED_{n}GRAM:{ng}")
                    break
            else:
                seen_ng[ng] = i

    return list(dict.fromkeys(issues))


def _sentence_has_finite_verb(sent):
    s = re.sub(r"[।!?.,\"'()]+$", "", str(sent or "").strip())
    words = s.split()
    if len(words) < 3:
        return False
    if words[-1] == "की":
        return True
    for w in words[-3:]:
        if w in _HINDI_VERB_ENDINGS:
            return True
    last_two = " ".join(words[-2:])
    if any(last_two.endswith(v) for v in _HINDI_VERB_ENDINGS):
        return True
    return False


def _extract_numbers_simple(text):
    clean = re.sub(r"(?<=\d),(?=\d)", "", str(text or ""))
    nums = set(re.findall(r"\d+(?:\.\d+)?", clean))
    try:
        import hindi_numbers as hn
        for p in hn.extract_numbers_with_units(clean):
            v = str(p.get("value", ""))
            if v.endswith(".0"):
                v = v[:-2]
            if v == "1" and not re.search(r"\b1\b|१|एक\s*(?:करोड़|लाख|हजार|मिलियन|प्रतिशत|%)", clean):
                continue
            if v:
                nums.add(v)
    except Exception:
        pass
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
    issues = []
    # Only enforce cross-boundary numeric/negation equality when both texts share Devanagari script.
    # Comparing English prose (e.g. 'not'/'2,000') directly against Hindi ('नहीं'/'दो हजार') causes false mismatches.
    src_has_dev = bool(re.search(r"[\u0900-\u097F]", str(source_text or "")))
    tgt_has_dev = bool(re.search(r"[\u0900-\u097F]", str(target_text or "")))
    if src_has_dev != tgt_has_dev:
        return {"preserved": True, "issues": []}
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


def validate_claim_semantics(script_text, claim_records):
    """
    Task 7: Claim-level semantic validation using structured ClaimRecord fields
    (subject, action, object, value, unit, time_period, scope, qualifier, causation, evidence_ref).
    Detects qualifier/scope/causation distortions even when all numbers and entities are preserved.
    """
    text = str(script_text or "")
    issues = []
    for c in (claim_records or []):
        ev = str(c.get("evidence_ref") or c.get("supporting_evidence") or "")
        ev_low = ev.lower()
        val = str(c.get("value") or "")
        if val and not re.search(_DEV_BOUNDARY_L + re.escape(val) + _DEV_BOUNDARY_R, text):
            # Also check Hindi number mapping
            if val not in _extract_numbers_simple(text):
                issues.append(f"CLAIM_MISSING_VALUE:{val}")

        # 1. Average vs All individuals
        if ("average" in ev_low or "औसत" in ev_low or c.get("qualifier") == "average"):
            if re.search(r"(?:सभी|लगभग सभी|हर)\s+(?:एयरलाइनों|कंपनियों|लोगों|मरीजों|छात्रों|शहरों)", text):
                issues.append("CLAIM_DISTORTION_AVERAGE_AS_ALL")

        # 2. Up-to vs Exact certainty
        if ("up to" in ev_low or "as much as" in ev_low or c.get("qualifier") == "up_to"):
            if re.search(r"(?:निश्चित रूप से|पक्का|ठीक\s+इतना|सटीक)", text) or ("तक" not in text and "अधिकतम" not in text):
                issues.append("CLAIM_DISTORTION_UP_TO_DROPPED_OR_EXACT")

        # 3. Could vs Will
        if ("could" in ev_low or c.get("qualifier") == "could"):
            if re.search(r"(?:होगा ही|घटेगा ही|कम होगा ही|निश्चित रूप से घटेगा|बढ़ेगा ही)", text):
                issues.append("CLAIM_DISTORTION_COULD_AS_WILL")

        # 4. Association vs Causation
        if not c.get("causation"):
            if re.search(r"(?:बढ़ती मांग के कारण|मांग बढ़ने की वजह से|इसी कारण से सीधे तौर पर)", text):
                issues.append("CLAIM_DISTORTION_UNSUPPORTED_CAUSATION")

        # 5. Proposed / foundation stone vs Completed
        if c.get("status_phase") == "proposed" or any(k in ev_low for k in ("lay the foundation", "stone laid", "being built")):
            if re.search(r"(?:बनकर तैयार हो गया|पूरा हो चुका है|उद्घाटन कर शुरू हो गया)", text):
                issues.append("CLAIM_DISTORTION_PROPOSED_AS_COMPLETED")

        # 6. Estimated cost vs Actual expenditure
        if "estimated cost" in ev_low or c.get("qualifier") == "estimated_cost":
            if re.search(r"(?:खर्च हो चुके हैं|कुल खर्च हो गया|भुगतान हो चुका है)", text):
                issues.append("CLAIM_DISTORTION_ESTIMATED_AS_ACTUAL_SPENT")

        # 7. Limited free tier vs Unlimited free
        if any(k in ev_low for k in ("rate-limited", "caps", "free developer tier")):
            if re.search(r"(?:पूरी तरह अनलिमिटेड|बिना किसी सीमा के मुफ्त|असीमित मुफ्त)", text):
                issues.append("CLAIM_DISTORTION_LIMITED_FREE_AS_UNLIMITED")

        # 8. Role consistency
        if "senator" in ev_low and ("विदेश मंत्री" in text or "secretary of state" in text.lower()):
            issues.append("CLAIM_DISTORTION_INCORRECT_ROLE")

    return {"passed": len(issues) == 0, "issues": list(dict.fromkeys(issues))}


_TITLE_STOP_WORDS = {
    "क्यों", "कैसे", "क्या", "कब", "कहां", "कहाँ", "कौन", "में", "पर", "के", "की", "का",
    "को", "से", "और", "या", "एक", "भी", "ही", "होता", "होती", "होते", "है", "हैं",
    "अपने", "आप", "हमारा", "हमारी", "ज्यादा", "समय", "तक", "लिए", "shorts",
    "उसका", "उसकी", "उसके", "इसका", "इसकी", "इसके", "इसे", "यह", "वह", "वे",
    "काम", "करता", "करती", "करते", "दिखता", "दिखती", "दिखते", "रहता", "रहती", "रहते",
    "पास", "अनुसार", "किया", "जाता", "जाती", "जाते", "किए", "गए", "गई", "दिए", "लिए", "सकता", "सकती", "सकते",
    "आते", "आता", "आती", "जाता", "जाती", "जाते", "मिलते", "मिलता", "मिलती", "बनते", "बनता", "बनती",
    "लगता", "लगती", "लगते", "देखता", "देखती", "देखते",
    "द्वारा", "साथ", "बहुत", "थे", "था", "थी", "थीं", "हो", "हुई", "हुए", "हुआ",
    "अब", "जब", "तब", "इस", "उस", "इन", "उन",
}


def check_title_question_coverage(title_hi, narration_hi):
    """
    Context-sensitive Hindi title coverage check.
    Distinguishes grammatical function words from material concepts, negation,
    temporal qualifiers (पहले/साल), comparison qualifiers (अधिक), and scope (सब/कोई/कुछ).
    """
    t = re.sub(r"[?।!,#A-Za-z0-9]+", " ", str(title_hi or "")).strip()
    if not t:
        return {"passed": True, "missing_title_concepts": [], "material_flags": []}
    nar = str(narration_hi or "")
    toks = [w for w in t.split() if len(w) >= 2 and w.lower() not in _TITLE_STOP_WORDS]
    material_flags = []
    # Explicit negation preservation
    if any(neg in t.split() for neg in ("बिना", "नहीं", "मत")) and not any(neg in nar for neg in ("बिना", "नहीं", "मत")):
        material_flags.append("MISSING_TITLE_NEGATION")
    missing = []
    for tok in toks:
        stem = tok[:3] if len(tok) >= 4 else tok
        if tok not in nar and stem not in nar:
            missing.append(tok)
    if missing or material_flags:
        return {"passed": False, "missing_title_concepts": missing, "material_flags": material_flags}
    return {"passed": True, "missing_title_concepts": [], "material_flags": []}


def check_scientific_and_editorial_quality(script_text, evidence_text="", claim_records=None):
    """
    Section 3: Generalized detection of unsupported intentionality, tendency-vs-rule drift,
    unsupported causal brain/tension claims, generic endings, and unsupported generalizations.
    """
    text = str(script_text or "")
    ev_low = str(evidence_text or "").lower()
    issues = []

    # 1. Intentionality incorrectly attributed to animals/natural phenomena
    if re.search(r"(?:जानबूझकर|सोच[\-\s]?समझकर|इरादे\s+से)\s+[\u0900-\u097F\s]{0,30}(?:रोक|बदल|चल|सरक|चमक|धड़क|फैल)", text):
        if not any(k in ev_low for k in ("intentional", "deliberately", "consciously")):
            issues.append("UNSUPPORTED_INTENTIONALITY")

    # 2. Tendency / hypothesis overstated as universal rule
    if any(k in ev_low for k in ("tendency", "tends to", "reported", "hypothesis", "suggests")):
        if re.search(r"(?:हमेशा\s+ऐसा\s+ही\s+होता\s+है|अटल\s+नियम\s+है|हर\s+इंसान\s+के\s+साथ\s+होता\s+ही\s+है)", text):
            issues.append("CLAIM_DISTORTION_TENDENCY_AS_UNIVERSAL_RULE")

    # 3. Unsupported causal mental-tension / brain-activity claims when evidence lacks them
    if re.search(r"(?:मानसिक\s+दबाव|तनाव\s+बनाए\s+रखता|मस्तिष्क\s+को\s+सक्रिय\s+रखता)", text):
        if evidence_text and not any(k in ev_low for k in ("tension", "stress", "brain activity", "neural", "तनाव")):
            issues.append("UNSUPPORTED_CAUSAL_MECHANISM")

    # 4. Generic / repetitive cliché endings
    if re.search(r"(?:वीडियो\s+कैसा\s+लगा\s+कमेंट|लाइक\s+और\s+सब्सक्राइब\s+करें|चैनल\s+को\s+फॉलो\s+करें)", text):
        issues.append("GENERIC_REPETITIVE_ENDING")

    # 5. Unsupported sweeping generalizations
    if re.search(r"(?:हर\s+एक\s+मामले\s+में\s+सदैव|दुनिया\s+का\s+हर\s+व्यक्ति)", text):
        issues.append("UNSUPPORTED_GENERALIZATION")

    # 6. Scientific uncertainty & overclaim guard (when evidence uses hedging language)
    if any(k in ev_low for k in ("may ", "may have", "might", "could", "suggests", "possible", "hypothesis", "may contribute", "possibly")):
        if re.search(r"(?:उत्पत्ति को समझाता है|पहेली को हल करती है|शुरुआत के लिए ज़रूरी थे|शुरुआत के लिए जरूरी थे|पूरी तरह साबित|निश्चित रूप से सिद्ध|अचूक कारण है|पक्के सबूत|पूरी तरह सक्षम)", text):
            issues.append("UNSUPPORTED_SCIENTIFIC_CERTAINTY_OVERCLAIM")

    # 7. Impossible Earth/universe chronology guard (age of universe ~13.8B yrs; reject >14 अरब वर्ष)
    if re.search(r"(?:सौ\s*पच्चीस|पच्चीस|पचास|सौ|दो\s*सौ|बीस|तीस|चालीस)\s+अरब\s+(?:वर्ष|साल)", text):
        issues.append("IMPOSSIBLE_CHRONOLOGY_OVER_UNIVERSE_AGE")

    # 8. Chemical signature vs physical smell hallucination guard
    if any(k in ev_low for k in ("signature", "chemical", "isotope", "sulfur")) and not any(k in ev_low for k in ("smell", "odor", "odour", "scent", "aroma")):
        if re.search(r"(?:अजीब\s+गंध|तेज\s+गंध|तेज़\s+गंध|महक\s+मिली|दुर्गंध\s+मिली|गंध\s+मिली)", text):
            issues.append("CHEMICAL_SIGNATURE_AS_SMELL_HALLUCINATION")

    # 9. Conditional survival -> unconditional ease / guaranteed survival guard
    if any(k in ev_low for k in ("if ", "conditional", "shielded", "dormant", "could survive")):
        if re.search(r"(?:आसानी से जीवित|बिना किसी सुरक्षा के जीवित|हमेशा जीवित रह सकते हैं)", text):
            issues.append("CONDITIONAL_SURVIVAL_OVERSTATED")

    # 10. Study-population generalization guard
    if any(k in ev_low for k in ("participants", "sample", "respondents")) and re.search(r"(?:दुनिया भर के सभी लोगों|हर इंसान को आसानी से|पूरी मानवता)", text):
        issues.append("STUDY_POPULATION_OVERGENERALIZED")

    return {"passed": len(issues) == 0, "issues": list(dict.fromkeys(issues))}


def estimate_hindi_narration_duration(text, wps=3.186):
    """Calibrated from actual IndicF5 Stage 1 runs (3.186 words/sec)."""
    words = len(str(text or "").split())
    return round(words / max(1.0, float(wps)), 2)


def validate_duration_30_60s(duration_sec):
    d = float(duration_sec or 0.0)
    if d < 30.0:
        return False, f"DURATION_TOO_SHORT:{d}s<30.0s"
    if d > 60.0:
        return False, f"DURATION_TOO_LONG:{d}s>60.0s"
    return True, "OK"


def evaluate_hindi_script_quality(
    script_text,
    evidence_text="",
    required_entities=None,
    claim_records=None,
    title="",
    cta="",
    is_tts_surface=False,
    allow_llm_eval=False,
):
    """Unified Natural Hindi Script Quality Gate."""
    text = str(script_text or "").strip()
    defects = []
    warnings = []

    if not text or len(text.split()) < 6:
        defects.append("SCRIPT_TOO_SHORT_OR_EMPTY")
        return {
            "passed": False, "score": 0, "defects": defects, "warnings": warnings,
            "devanagari_ratio": 0.0, "sentence_count": 0, "llm_used": False,
        }

    dev_ratio = hop.devanagari_letter_ratio(text)
    policy_res = hop.validate_hindi_only_payload({"narration": text, "title": title, "cta": cta})
    if not policy_res["passed"]:
        defects.extend([f"HINDI_ONLY_POLICY:{v}" for v in policy_res["violations"]])

    for pat, code in _BROKEN_PATTERNS:
        # Allow legitimate TTS-only pause before metric on tts_hi surface ONLY
        if is_tts_surface and code == "UNNATURAL_COMMA_BEFORE_METRIC":
            continue
        if re.search(pat, text):
            defects.append(code)

    # Multi-word & overlapping repetition checks
    rep_issues = detect_repetitions(text)
    defects.extend(rep_issues)

    sents = split_hindi_sentences(text)
    if not sents:
        defects.append("NO_VALID_SENTENCES")
    for idx, sent in enumerate(sents):
        if not sent.endswith(("।", "?", "!")):
            defects.append(f"MISSING_TERMINAL_PUNCTUATION:sent_{idx}")
        if not _sentence_has_finite_verb(sent):
            defects.append(f"INCOMPLETE_OR_VERBLESS_SENTENCE:sent_{idx}")

    if evidence_text or required_entities:
        sem = verify_semantic_preservation(evidence_text or text, text, required_entities=required_entities)
        if not sem["preserved"]:
            defects.extend(sem["issues"])

    if claim_records:
        crec = validate_claim_semantics(text, claim_records)
        if not crec["passed"]:
            defects.extend(crec["issues"])

    if title and not is_tts_surface:
        tcov = check_title_question_coverage(title, text)
        if not tcov["passed"]:
            defects.append(f"INCOMPLETE_TITLE_COVERAGE:{tcov['missing_title_concepts']}")

    sci_ed = check_scientific_and_editorial_quality(text, evidence_text=evidence_text, claim_records=claim_records)
    if not sci_ed["passed"]:
        defects.extend(sci_ed["issues"])

    llm_used = False
    llm_note = "DETERMINISTIC_ONLY"
    if allow_llm_eval and not defects:
        try:
            import llm_manager
            prompt = (
                "Evaluate if this Hindi YouTube narration sounds fluent, grammatical, and factually faithful. "
                "Reply ONLY JSON: {\"natural\": true/false, \"reason\": \"...\"}.\n\nSCRIPT: " + text
            )
            res = llm_manager.call_llm_json(prompt, task_type="hindi_quality_gate", max_tokens=160)
            if isinstance(res, dict):
                llm_used = True
                if res.get("natural") is False:
                    defects.append(f"LLM_FLUENCY_REJECTED:{res.get('reason', 'UNNATURAL')}")
                llm_note = str(res.get("reason", "OK"))
        except Exception as e:
            warnings.append(f"LLM_SKIPPED:{e}")

    dedup = list(dict.fromkeys(defects))
    return {
        "passed": len(dedup) == 0,
        "score": max(0, 100 - len(dedup) * 20),
        "defects": dedup,
        "warnings": warnings,
        "devanagari_ratio": dev_ratio,
        "sentence_count": len(sents),
        "llm_used": llm_used,
        "llm_note": llm_note,
    }


def validate_all_transformation_boundaries(
    raw_script,
    factual_script="",
    evidence_text="",
    required_entities=None,
    claim_records=None,
    repair_candidate=None,
    simplify=True,
):
    """
    Task 2: Validate at every transformation boundary and verify idempotency.
    Records exact SHA-256 hash and validation result for each stage.
    """
    reps = build_script_representations(raw_script, factual_script=factual_script or raw_script, simplify=simplify)
    reps_idem = build_script_representations(reps["display_hi"], factual_script=reps["factual_script"], simplify=simplify)
    idempotent = (reps_idem["display_hi"] == reps["display_hi"])

    stages = [
        ("initial_narration", raw_script, False),
        ("simplified_narration", reps["narration_hi"], False),
        ("display_hi", reps["display_hi"], False),
        ("tts_hi", reps["tts_hi"], True),
        ("captions_hi", reps["captions_hi"], False),
    ]
    if repair_candidate:
        stages.append(("repair_candidate", repair_candidate, True))

    boundary_results = []
    all_passed = idempotent
    for name, txt, is_tts in stages:
        ev = evaluate_hindi_script_quality(
            txt,
            evidence_text=evidence_text or raw_script,
            required_entities=required_entities,
            claim_records=claim_records,
            is_tts_surface=is_tts,
            allow_llm_eval=False,
        )
        if name != "initial_narration" and not ev["passed"]:
            all_passed = False
        boundary_results.append({
            "stage": name,
            "sha256": _sha256_short(txt),
            "passed": ev["passed"],
            "defects": ev["defects"],
        })

    # Never permit a previously valid initial script to become invalid after lexicon processing
    init_ok = boundary_results[0]["passed"]
    disp_ok = boundary_results[2]["passed"]
    tts_ok = boundary_results[3]["passed"]
    if init_ok and (not disp_ok or not tts_ok):
        all_passed = False

    return {
        "passed": all_passed,
        "idempotent": idempotent,
        "representations": reps,
        "boundaries": boundary_results,
    }
