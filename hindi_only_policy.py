"""
Stage 0 Isolated Hindi-Only Language Policy Validator.
Covers narration, captions, titles, descriptions, thumbnail_text, labels, cta, and dialogue.
Isolated from active V2.3.4.2 production orchestrator until owner approval.
"""

import re

ALLOWED_EXCEPTIONS = {
    "ISRO", "NASA", "AI", "API", "CLI", "CPU", "GPU", "RAM", "LLM", "PDF", "DNA", "RNA",
    "CO2", "O2", "H2O", "PH", "UV", "LED", "USB", "UPI", "RBI", "GDP", "IIT", "DRDO",
    "UNESCO", "WHO", "UNICEF", "COVID", "5G", "4G", "3D", "HD", "JSON", "HTML", "HTTP",
    "HTTPS", "SQL", "ML", "NLP", "AR", "VR", "EV", "SOLAR", "SHORTS",
}

FIELD_MIN_DEVANAGARI_RATIO = {
    "narration": 0.85,
    "captions": 0.85,
    "title": 0.75,
    "description": 0.70,
    "thumbnail_text": 0.75,
    "labels": 0.70,
    "cta": 0.80,
    "dialogue": 0.85,
}


def _strip_allowed_tokens(text):
    t = re.sub(r"https?://\S+", " ", str(text or ""))
    t = re.sub(r"#[\w\u0900-\u097F]+", " ", t)
    t = re.sub(r"@[\w.-]+", " ", t)
    tokens = re.findall(r"[A-Za-z0-9_+-]+|[\u0900-\u097F]+", t)
    kept = []
    for tok in tokens:
        if re.fullmatch(r"[A-Za-z0-9_+-]+", tok):
            up = tok.upper()
            if up in ALLOWED_EXCEPTIONS or tok.isdigit() or re.fullmatch(r"[A-Z]{1,4}\d+|\d+[A-Za-z]{1,3}", tok):
                continue
        kept.append(tok)
    return " ".join(kept)


def devanagari_letter_ratio(text):
    cleaned = _strip_allowed_tokens(text)
    letters = [c for c in cleaned if c.isalpha()]
    if not letters:
        return 1.0 if re.search(r"[\u0900-\u097F]", str(text or "")) else 0.0
    dev = [c for c in letters if "\u0900" <= c <= "\u097F"]
    return round(len(dev) / len(letters), 3)


def validate_hindi_only_payload(payload):
    """
    Validate all viewer-facing surfaces against strict Hindi-only policy.
    Returns {passed: bool, violations: list, ratios: dict}.
    """
    violations = []
    ratios = {}
    for field, min_ratio in FIELD_MIN_DEVANAGARI_RATIO.items():
        val = payload.get(field)
        if not val:
            continue
        text = " ".join(val) if isinstance(val, list) else str(val)
        r = devanagari_letter_ratio(text)
        ratios[field] = r
        if r < min_ratio:
            violations.append(f"{field}: devanagari_ratio={r} < {min_ratio}")
        # Reject raw multi-word English sentences (>3 consecutive ASCII words not in exceptions)
        cleaned = _strip_allowed_tokens(text)
        if re.search(r"(?:\b[A-Za-z]{2,}\b\s+){3,}\b[A-Za-z]{2,}\b", cleaned):
            violations.append(f"{field}: multi-word English sentence detected")
        # Reject ordinary lowercase English words OR capitalized common English adjectives/phrases
        # leaking into strict Hindi narration/captions/title while allowing proper nouns (e.g., Aditya) and acronyms.
        if field in ("narration", "captions", "dialogue", "title"):
            leaked_en = [w for w in re.findall(r"\b[a-z]{3,}\b", cleaned) if w.upper() not in ALLOWED_EXCEPTIONS]
            # Also catch consecutive capitalized non-acronym words not preceded by sentence start (e.g., "Enigmatic Cosmic")
            common_en_cap = {
                "Enigmatic", "Cosmic", "Mysterious", "Ancient", "Secret", "Amazing", "Hidden",
                "Strange", "Weird", "Massive", "Giant", "Tiny", "Quantum", "Scientific", "Modern",
                "Study", "Research", "Discovery", "Evidence", "Theory", "Hypothesis",
            }
            for w in re.findall(r"\b[A-Z][a-z]{2,}\b", cleaned):
                if w in common_en_cap:
                    leaked_en.append(w)
            if leaked_en:
                violations.append(f"{field}: unallowed English words leaked: {sorted(set(leaked_en))[:6]}")
    return {"passed": len(violations) == 0, "violations": violations, "ratios": ratios}


def verify_fact_preservation_after_sanitization(original_text, sanitized_text):
    """Ensure Hindi-only sanitization does not strip numerical facts."""
    orig_nums = set(re.findall(r"\d+(?:\.\d+)?", str(original_text or "")))
    san_nums = set(re.findall(r"\d+(?:\.\d+)?", str(sanitized_text or "")))
    missing = sorted(orig_nums - san_nums)
    return {"preserved": len(missing) == 0, "missing_numbers": missing}
