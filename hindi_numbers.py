import re

DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
URDU_ARABIC_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

# Exact Hindi words 0-99
HINDI_0_99 = [
    "शून्य", "एक", "दो", "तीन", "चार", "पांच", "छह", "सात", "आठ", "नौ",
    "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस",
    "बीस", "इक्कीस", "बाइस", "तेइस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताइस", "अट्ठाइस", "उनतीस",
    "तीस", "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस",
    "चालीस", "इकतालीस", "बयालीस", "तैंतालीस", "चवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस", "उनचास",
    "पचास", "इक्यावन", "बावन", "तिरपन", "चौवन", "पचपन", "छप्पन", "सत्तावन", "अट्ठावन", "उनसठ",
    "साठ", "इकसठ", "बासठ", "तिरसठ", "चौंसठ", "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर",
    "सत्तर", "इकहत्तर", "बहत्तर", "तिहत्तर", "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उनासी",
    "अस्सी", "इक्यासी", "बयासी", "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी", "नवासी",
    "नब्बे", "इक्यानवे", "बानवे", "तिरानवे", "चौरानवे", "पचानवे", "छियानवे", "सत्तानवे", "अट्ठानवे", "निन्यानवे",
]

# Multilingual word -> numeric value mapping (Devanagari, Romanized Hindi, Urdu, English)
WORD_TO_NUM = {HINDI_0_99[i]: i for i in range(100)}
WORD_TO_NUM.update({
    # English 0-90
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    # Common Devanagari spelling variants
    "पाँच": 5, "छः": 6, "बाईस": 22, "तेईस": 23, "सत्ताईस": 27, "अट्ठाईस": 28,
    # Romanized Hindi variants (observed in ASR)
    "shunya": 0, "ek": 1, "do": 2, "teen": 3, "char": 4, "panch": 5, "paanch": 5,
    "chhah": 6, "chhe": 6, "chha": 6, "chhai": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15, "solah": 16, "sola": 16,
    "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachis": 25, "pachchis": 25,
    "chhabbis": 26, "chabhis": 26, "tees": 30, "chalis": 40, "tentalis": 43, "taintalis": 43, "tantalis": 43, "तेतालिस": 43,
    "unchas": 49, "pachas": 50, "saath": 60, "sattar": 70, "ikattar": 71, "ikhattar": 71,
    "assi": 80, "nabbe": 90, "baanve": 92, "ninyanve": 99,
    "चौदा": 14, "जोदा": 14, "چوڑاہ": 14,
    # Urdu script number words (observed in Whisper Hindi/Urdu output)
    "صفر": 0, "ایک": 1, "دو": 2, "تین": 3, "چار": 4, "پانچ": 5, "چھ": 6, "چھا": 6, "سات": 7, "آٹھ": 8, "نو": 9,
    "دس": 10, "گیارہ": 11, "بارہ": 12, "تیرہ": 13, "چودہ": 14, "پندرہ": 15, "سولہ": 16, "صولہ": 16,
    "سترہ": 17, "اٹھارہ": 18, "انیس": 19, "بیس": 20, "تیس": 30, "چالیس": 40, "تینتالیس": 43,
    "انچاس": 49, "پچاس": 50, "ساٹھ": 60, "ستر": 70, "اکتتر": 71, "اسی": 80, "نوے": 90, "بانوے": 92,
})

SCALE_WORDS = {
    "सौ": 100, "sau": 100, "hundred": 100, "سو": 100,
    "हजार": 1000, "हज़ार": 1000, "hazar": 1000, "hazaar": 1000, "hasar": 1000, "hasaar": 1000, "hajar": 1000, "thousand": 1000, "ہزار": 1000,
    "लाख": 100000, "lakh": 100000, "lac": 100000, "lacs": 100000, "لاکھ": 100000,
    "करोड़": 10000000, "करोड": 10000000, "crore": 10000000, "cr": 10000000, "karod": 10000000, "karor": 10000000, "karud": 10000000, "کروڑ": 10000000,
    "मिलियन": 1000000, "million": 1000000, "ملین": 1000000,
    "बिलियन": 1000000000, "billion": 1000000000,
}

UNIT_PATTERNS = [
    (r"(?:%|प्रतिशत|percent|फीसदी)", "PERCENT"),
    (r"(?:bps|बेसिस\s*पॉइंट|basis\s*points?)", "BPS"),
    (r"(?:करोड़|crore|cr|کروڑ)", "INR_CRORE"),
    (r"(?:लाख|lakh|lac|لاکھ)", "INR_LAKH"),
    (r"(?:km|किलोमीटर|kilometer)", "KM"),
    (r"(?:million|मिलियन|ملین)", "MILLION"),
    (r"(?:billion|बिलियन)", "BILLION"),
    (r"(?:₹|rs\.?|रुपये|rupees?)", "INR"),
    (r"(?:\$|usd|dollar)", "USD"),
    (r"(?:साल|वर्ष|years?|yr)", "YEARS"),
    (r"(?:हजार|हज़ार|thousand|ہزار)", "COUNT"),
]


def _fmt_num(val):
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.4f}".rstrip("0").rstrip(".")


def verbalize_int_hi(n):
    """Deterministically verbalize non-negative integer n in Indian Hindi system."""
    n = int(n)
    if n < 0:
        return "माइनस " + verbalize_int_hi(-n)
    if n < 100:
        return HINDI_0_99[n]
    parts = []
    if n >= 10000000:
        parts.append(verbalize_int_hi(n // 10000000) + " करोड़")
        n %= 10000000
    if n >= 100000:
        parts.append(verbalize_int_hi(n // 100000) + " लाख")
        n %= 100000
    if n >= 1000:
        parts.append(verbalize_int_hi(n // 1000) + " हजार")
        n %= 1000
    if n >= 100:
        parts.append(HINDI_0_99[n // 100] + " सौ")
        n %= 100
    if n > 0:
        parts.append(HINDI_0_99[n])
    return " ".join(parts)


def verbalize_number_hi(num_str):
    """Verbalize integer or decimal number string into natural spoken Hindi."""
    clean = str(num_str).translate(DEVANAGARI_DIGITS).translate(URDU_ARABIC_DIGITS).replace(",", "").strip()
    if "." in clean:
        ip, fp = clean.split(".", 1)
        int_w = verbalize_int_hi(int(ip)) if ip else "शून्य"
        dec_w = " ".join(HINDI_0_99[int(d)] for d in fp if d.isdigit())
        return f"{int_w} दशमलव {dec_w}".strip()
    return verbalize_int_hi(int(clean))


def verbalize_hindi_text(text):
    """Convert numerical expressions in Hindi/Hinglish text into natural spoken Hindi for TTS."""
    s = str(text or "")
    # 1. Currency + crore/lakh: ₹6,000 crore / ₹6,000 करोड़ -> छह हजार करोड़ रुपये
    s = re.sub(
        r"₹\s*([\d,]+(?:\.\d+)?)\s*(?:करोड़|crore)\s*(?:रुपये)?",
        lambda m: f"{verbalize_number_hi(m.group(1))} करोड़ रुपये",
        s, flags=re.IGNORECASE,
    )
    # 2. 1 million / 1M+ -> दस लाख
    s = re.sub(r"\b1\s*(?:million|मिलियन|m\+?)\b", "दस लाख", s, flags=re.IGNORECASE)
    # 3. Percentages: 6% -> छह प्रतिशत
    s = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*%", lambda m: f"{verbalize_number_hi(m.group(1))} प्रतिशत", s)
    # 4. Basis points: 50 bps -> पचास बेसिस पॉइंट
    s = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*bps\b", lambda m: f"{verbalize_number_hi(m.group(1))} बेसिस पॉइंट", s, flags=re.IGNORECASE)
    # 5. km: 14.78 km -> चौदह दशमलव सात आठ किलोमीटर
    s = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s*km\b", lambda m: f"{verbalize_number_hi(m.group(1))} किलोमीटर", s, flags=re.IGNORECASE)
    # 6. Remaining numbers >= 10 (avoid touching small ordinals/articles unless numeric): e.g. 10,071, 16,649, 100+, 43
    s = re.sub(r"(?<![A-Za-z\d.])(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\+?(?![A-Za-z\d.])", lambda m: verbalize_number_hi(m.group(1)), s)
    return re.sub(r"\s+", " ", s).strip()


def simplify_approximate_number(val, unit="COUNT", is_approx=False):
    """Simplify approximate quantities when source explicitly states approximation."""
    if not is_approx:
        return val
    v = float(val)
    if v >= 1000:
        return int(round(v / 1000.0) * 1000)
    return val


def parse_multilingual_numbers(text):
    """
    Extract normalized numeric values from Hindi Devanagari, Urdu, Romanized Hindi, and English text.
    Never splits grouped digits like 10,000 -> 10 + 000.
    """
    if not text:
        return []
    s = str(text).translate(DEVANAGARI_DIGITS).translate(URDU_ARABIC_DIGITS)
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+(?:\.\d+)?)m\+?(?!\w)", lambda m: _fmt_num(float(m.group(1)) * 1000000), s, flags=re.IGNORECASE)
    # Normalize "दस लाख" / "ek million" -> 1000000 AND 1000000? Keep 1000000 consistently
    s = re.sub(r"\b(?:ek|एक|1)\s+(?:million|मिलियन|ملین)\b", "1000000", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:दस|das|10)\s+(?:लाख|lakh|لاکھ)", "1000000", s, flags=re.IGNORECASE)

    found = set()

    # 1. Decimal spoken phrases ("चौदह दशमलव सात आठ", "14 dashamlav 7-8")
    s_dec = re.sub(r"(?:दशमलोव|داشملوں|dashamlav)", "दशमलव", s, flags=re.IGNORECASE)
    s_dec = re.sub(r"(\d+)\s+10\s*love\s*(\d+)", r"\1 दशमलव \2", s_dec, flags=re.IGNORECASE)
    s_dec = re.sub(r"दशमलव\s+(\d)\s*-\s*(\d)", r"दशमलव \1 \2", s_dec)
    for m in re.finditer(r"(\S+)\s+(?:दशमलव|point)\s+(\S+)(?:\s+(\S+))?", s_dec, flags=re.IGNORECASE):
        w_int = WORD_TO_NUM.get(m.group(1).lower())
        d1 = WORD_TO_NUM.get(m.group(2).lower())
        d2 = WORD_TO_NUM.get((m.group(3) or "").lower())
        if w_int is not None and d1 is not None and 0 <= d1 <= 9:
            dec_str = f"{w_int}.{d1}" + (str(d2) if d2 is not None and 0 <= d2 <= 9 else "")
            found.add(dec_str)

    # 2. Tokenize and accumulate Indian compound numbers (e.g. "सोलह हजार छह सौ उनचास" -> 16649, "दस हजार इकहत्तर" -> 10071)
    tokens = re.findall(r"[\w\u0900-\u097F\u0600-\u06FF.]+", s.lower())
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        val = None
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            val = float(tok)
        elif tok in WORD_TO_NUM:
            val = float(WORD_TO_NUM[tok])

        if val is not None:
            j = i + 1
            # Consume compound Indian expression: e.g. X हजार [Y सौ] [Z]
            total = 0.0
            cur = val
            consumed_scale = False
            while j < len(tokens) and tokens[j] in SCALE_WORDS:
                sc_tok = tokens[j]
                sc_val = SCALE_WORDS[sc_tok]
                if sc_tok in ("करोड़", "करोड", "crore", "cr", "karod", "karor", "karud", "کروڑ", "लाख", "lakh", "lac", "lacs", "لاکھ"):
                    # Keep crore/lakh base magnitude (e.g. "6,000 crore" -> 6000) so unit-paired checks match cleanly
                    total += cur
                    cur = 0.0
                    consumed_scale = True
                    j += 1
                    break
                total += cur * sc_val
                cur = 0.0
                consumed_scale = True
                j += 1
                # Check next number part (e.g. "छह" in "सोलह हजार छह सौ उनचास", or "इकहत्तर" in "दस हजार इकहत्तर")
                if j < len(tokens):
                    ntok = tokens[j]
                    nval = float(ntok) if re.fullmatch(r"\d+(?:\.\d+)?", ntok) else WORD_TO_NUM.get(ntok)
                    if nval is not None:
                        cur = nval
                        j += 1
                        continue
                break
            final_val = total + cur if consumed_scale else val
            # Handle already-scaled thousands followed by 1..999 (e.g. "10,000 اکتتر" -> 10071)
            if not consumed_scale and val >= 1000 and int(val) % 1000 == 0 and j < len(tokens):
                ntok = tokens[j]
                nval = float(ntok) if re.fullmatch(r"\d+(?:\.\d+)?", ntok) else WORD_TO_NUM.get(ntok)
                if nval is not None and 0 < nval < 1000:
                    found.add(_fmt_num(val + nval))
            found.add(_fmt_num(final_val))
            i = j
            continue
        i += 1

    return sorted(found)


def _detect_unit(context_text):
    low = (context_text or "").lower()
    for pat, unit in UNIT_PATTERNS:
        if re.search(pat, low, flags=re.IGNORECASE):
            return unit
    return "COUNT"


def build_numerical_manifest(phrases, claim_verifications=None):
    """
    Build structured numerical manifest ONLY from approved spoken narration (phrases[i]['hi']).
    Ignores indefinite non-quantitative 'एक' unless paired with a unit (e.g. एक लाख/करोड़/मिलियन).
    """
    manifest = []
    claims = claim_verifications or []
    default_ev = claims[0].get("supporting_evidence", "") if claims else ""
    c_idx = 0

    for s_idx, ph in enumerate(phrases or []):
        hi_txt = (ph.get("hi") or "").strip()
        en_txt = (ph.get("en") or "").strip()
        if not hi_txt:
            continue
        # Extract explicit digit quantities and unit-paired spoken quantities from approved narration ONLY
        nums = parse_multilingual_numbers(hi_txt)
        for num_str in nums:
            # Skip standalone "1" if it came only from indefinite article "एक" without a unit/digit
            if num_str == "1" and not re.search(r"\b1\b|१|एक\s*(?:करोड़|लाख|हजार|मिलियन|प्रतिशत|%)", hi_txt):
                continue
            c_idx += 1
            unit = _detect_unit(f"{hi_txt} {en_txt}")
            spoken_form = verbalize_number_hi(num_str)
            manifest.append({
                "claim_id": f"claim_{c_idx:02d}",
                "source_value": num_str,
                "normalized_value": float(num_str) if "." in num_str else int(num_str),
                "unit": unit,
                "source_evidence": default_ev[:180],
                "approved_spoken_form": spoken_form,
                "expected_visual_form": num_str,
                "sentence_id": s_idx,
                "audio_start_sec": ph.get("audio_start_sec"),
                "audio_end_sec": ph.get("audio_end_sec"),
                "materiality": "critical",
                "verification_status": "PENDING",
            })
    return manifest
