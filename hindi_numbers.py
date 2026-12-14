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
    # Common Devanagari spelling & Whisper ASR phonetic variants (unambiguous only; ambiguous tokens are context-gated below)
    "पाँच": 5, "पाच": 5, "पाज": 5, "छः": 6, "साद": 7, "आत": 8, "आट": 8, "बारा": 12,
    "पन्द्रह": 15, "पन्द्रा": 15, "पंद्रा": 15, "पंद्र": 15, "सोला": 16, "अतारा": 18, "उनी": 19, "उन्नी": 19, "उनीस": 19, "भीस": 20, "एक्कीस": 21, "एककीस": 21,
    "बाईस": 22, "तेईस": 23, "चोबीस": 24, "पच्छीस": 25, "छब्बीस": 26,
    "सत्ताईस": 27, "सत्टाइस": 27, "अट्ठाईस": 28, "तैतालीस": 43, "तैन्तालीस": 43, "तैंतालिस": 43, "तैतालिस": 43, "पन्तालीस": 45, "सैतालीस": 47, "सैतालिस": 47, "सैंतालिस": 47, "अर्टालीस": 48,
    "पच्पन": 55, "बासठ": 62, "बासत": 62, "पैसट": 65, "उनतर": 69, "उनत्तर": 69, "इकतर": 71, "पच्छतर": 75,
    "चौरासी": 84, "नबबे": 90, "एक्यानवे": 91,
    "अद्टीस": 38, "अड़तीस": 38, "सैटीस": 37, "सेर्टीस": 37,
    # Romanized Hindi variants (observed in ASR)
    "shunya": 0, "ek": 1, "do": 2, "teen": 3, "char": 4, "panch": 5, "paanch": 5,
    "chhah": 6, "chhe": 6, "chha": 6, "chhai": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10,
    "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15, "solah": 16, "sola": 16,
    "satrah": 17, "atharah": 18, "unnis": 19, "unni": 19, "उनी": 19, "اُنی": 19, "bees": 20, "pachis": 25, "pachchis": 25,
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
    "हजार": 1000, "हज़ार": 1000, "हाजा": 1000, "हजा": 1000, "हसार": 1000, "hazar": 1000, "hazaar": 1000, "hasar": 1000, "hasaar": 1000, "hajar": 1000, "thousand": 1000, "ہزار": 1000,
    "लाख": 100000, "लाक": 100000, "lakh": 100000, "lac": 100000, "lacs": 100000, "لاکھ": 100000,
    "करोड़": 10000000, "करोड": 10000000, "crore": 10000000, "cr": 10000000, "karod": 10000000, "karor": 10000000, "karud": 10000000, "کروڑ": 10000000,
    "मिलियन": 1000000, "मिल्यन": 1000000, "million": 1000000, "ملین": 1000000,
    "बिलियन": 1000000000, "बिल्यन": 1000000000, "भिल्यन": 1000000000, "billion": 1000000000,
}

UNIT_PATTERNS = [
    (r"(?:%|प्रतिशत|\bpercent\b|फीसदी)", "PERCENT"),
    (r"(?:\bbps\b|बेसिस\s*(?:पॉइंट|प्वाइंट)|basis\s*points?)", "BASIS_POINTS"),
    (r"(?:टोकन|\btokens?\b|context\s*window)", "TOKEN_COUNT"),
    (r"(?:करोड़|\bcrore\b|\bcr\b|کروڑ)", "INR_CRORE"),
    (r"(?:लाख|\blakh\b|\blac\b|لاکھ)", "INR_LAKH"),
    (r"(?:\bkm\b|किलोमीटर|\bkilometer\b)", "DISTANCE_KM"),
    (r"(?:₹|\brs\.?(?=\s|\d|$)|रुपये|रुपए|\brupees?\b)", "INR"),
    (r"(?:\$|\busd\b|\bdollar\b)", "USD"),
    (r"(?:साल|सालों|वर्ष|वर्षों|महीने|महीनों|माह|घंटे|घंटों|मिनट|सेकंड|दिन|दिनों|\byears?\b|\byrs?\b|\bmonths?\b|\bhours?\b|\bminutes?\b|\bdays?\b)", "DURATION"),
    (r"(?:हजार|हज़ार|\bthousand\b|ہزار)", "COUNT"),
]

MONTH_NAMES_RE = (
    r"(?:जनवरी|फरवरी|फ़रवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|अक्तूबर|नवंबर|दिसंबर|"
    r"january|february|march|april|may|june|july|august|september|october|november|december|"
    r"jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
)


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


def verbalize_year_hi(year_int):
    """Natural Hindi spoken form for historical and modern years (e.g. 1971 -> उन्नीस सौ इकहत्तर)."""
    y = int(year_int)
    if 1100 <= y <= 1999:
        cent = y // 100
        rem = y % 100
        if rem == 0:
            return f"{HINDI_0_99[cent]} सौ"
        return f"{HINDI_0_99[cent]} सौ {HINDI_0_99[rem]}"
    return verbalize_int_hi(y)


def verbalize_number_hi(num_str, unit=None):
    """Verbalize integer or decimal number string into natural spoken Hindi."""
    clean = str(num_str).translate(DEVANAGARI_DIGITS).translate(URDU_ARABIC_DIGITS).replace(",", "").strip()
    if unit == "YEAR" and clean.isdigit():
        return verbalize_year_hi(int(clean))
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
    # 1b. Currency + lakh: ₹15 lakh / ₹15 लाख -> पंद्रह लाख रुपये
    s = re.sub(
        r"₹\s*([\d,]+(?:\.\d+)?)\s*(?:लाख|lakh|lac)\s*(?:रुपये)?",
        lambda m: f"{verbalize_number_hi(m.group(1))} लाख रुपये",
        s, flags=re.IGNORECASE,
    )
    # 1c. Plain currency: ₹500 -> पांच सौ रुपये
    s = re.sub(
        r"₹\s*([\d,]+(?:\.\d+)?)\b",
        lambda m: f"{verbalize_number_hi(m.group(1))} रुपये",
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
    # 6. Historical/modern years in year/date context (e.g. 16 दिसंबर 1971, सन 1971, 1971 में, 2026 को)
    s = re.sub(
        rf"(?:(?:सन|साल|वर्ष|{MONTH_NAMES_RE})\s+)(\b(?:19\d\d|20\d\d)\b)",
        lambda m: m.group(0).replace(m.group(1), verbalize_year_hi(int(m.group(1)))),
        s, flags=re.IGNORECASE,
    )
    s = re.sub(
        r"\b(19\d\d|20\d\d)\b(?=\s*(?:में|को|की|के|का|से|तक|ईस्वी|साल|वर्ष))",
        lambda m: verbalize_year_hi(int(m.group(1))),
        s, flags=re.IGNORECASE,
    )
    # Any remaining bare 4-digit 19xx (without currency/count/comma) is almost always a year in Hindi news
    s = re.sub(r"(?<![,\d.])\b(19\d\d)\b(?![,\d.])", lambda m: verbalize_year_hi(int(m.group(1))), s)
    # 7. Remaining numbers (e.g. 10,071, 16,649, 100+, 43)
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
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s+(?:million|मिलियन|मिल्यन|ملین)\b", lambda m: _fmt_num(float(m.group(1)) * 1000000), s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+(?:\.\d+)?)\s+(?:billion|बिलियन|बिल्यन|भिल्यन)\b", lambda m: _fmt_num(float(m.group(1)) * 1000000000), s, flags=re.IGNORECASE)
    s = re.sub(r"\b(?:ek|एक)\s+(?:million|मिलियन|मिल्यन|ملین)\b", "1000000", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:दस|das|10)\s+(?:लाख|लाक|lakh|لاکھ)", "1000000", s, flags=re.IGNORECASE)

    # Pre-normalize Whisper Devanagari & Romanized compound splits
    s = re.sub(r"(?:दशम\s*लोग|दशम\s*लव|दशम\s*लो|तशम\s*लोग|तशम\s*लव|दशमलोव|داشملوں|dashamlav)", "दशमलव", s, flags=re.IGNORECASE)
    s = re.sub(r"(?:उन्नी|उनी)\s*सोच\s+और\s+आसी", "उन्नीस सौ चौरासी", s)
    s = re.sub(r"(?:उन्नी|उनी)\s*(?:सो|सौ|सुब|सुप|सु|सा)", "उन्नीस सौ", s)
    s = re.sub(r"उन्नीसो|उनीसो", "उन्नीस सौ", s)
    s = re.sub(r"चाहाजार|चहजार", "छह हजार", s)
    s = re.sub(r"नाद्रों|नौद्रोन", "नौ ड्रोन", s)
    s = re.sub(r"दो\s*हाजार|दोहाजार|तो\s*हाँसार", "दो हजार", s)
    s = re.sub(r"(?:चब|छब|सब)\s*भीस", "छब्बीस", s)
    s = re.sub(r"(पच्पन्|पच्पन|पचपन|चै)(?=(?:प्रती|प्रति|बिल्यन|भिल्यन|बिलियन))", r"\1 ", s)
    s = re.sub(r"से\s*तालीस", "सैंतालीस", s)
    s = re.sub(r"सोच\s+और\s+आसी|सौ\s+और\s+आसी", "सौ चौरासी", s)
    s = re.sub(r"unisho", "unnis sau", s, flags=re.IGNORECASE)
    # Context-gated ambiguous ASR phonetic tokens (never convert outside numeric/unit context)
    s = re.sub(r"(?<!के\s)\bसाथ(?=\s+(?:दशमलव|प्रतिशत|प्रतीषत|करोड़|लाख|हजार|हसार|सौ|सो|सु|दिसंबर|दिसमपर|दसमळ))", "सात", s)
    s = re.sub(r"\bतो(?=\s+(?:जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|अक्तूबर|नवंबर|दिसंबर))", "दो", s)
    s = re.sub(r"\bपाथ(?=\s*(?:सौ|सो|सु|दशमलव|प्रतिशत|प्रतीषत|करोड़|लाख|हजार|हसार))", "पांच", s)
    s = re.sub(r"\bच्या(?=\s*(?:प्रतिशत|प्रतीषत|दशमलव|करोड़|लाख|हजार|सौ|सो))", "छह", s)
    s = re.sub(r"\bचै(?=\s*(?:प्रतिशत|प्रतीषत|बिल्यन|भिल्यन|बिलियन|दशमलव))", "छह", s)
    s = re.sub(r"\bनाँ(?=\s*(?:बिल्यन|भिल्यन|बिलियन|प्रतिशत|प्रतीषत|करोड़|लाख|हजार))", "नौ", s)
    s = re.sub(r"\b(एक|दो|तीन|चार|पांच|पाँच|पाच|छह|सात|आठ|आट|नौ|उन्नीस|उनीस|उन्नी|उनी)\s+(?:सो|सुब|सुप|सु)\b", r"\1 सौ", s)

    found = set()

    # 1. Decimal spoken phrases ("चौदह दशमलव सात आठ", "14 dashamlav 7-8")
    # Mask matched decimal spans so their integer/fractional parts are not emitted as standalone numbers.
    s_dec = s
    s_dec = re.sub(r"(\d+)\s+10\s*love\s*(\d+)", r"\1 दशमलव \2", s_dec, flags=re.IGNORECASE)
    s_dec = re.sub(r"दशमलव\s+(\d)\s*-\s*(\d)", r"दशमलव \1 \2", s_dec)
    def _consume_dec(m):
        t1 = m.group(1).lower()
        t2 = m.group(2).lower()
        t3 = (m.group(3) or "").lower()
        w_int = int(t1) if t1.isdigit() else WORD_TO_NUM.get(t1)
        d1 = int(t2) if t2.isdigit() else WORD_TO_NUM.get(t2)
        d2 = int(t3) if t3.isdigit() else WORD_TO_NUM.get(t3)
        if w_int is not None and d1 is not None and 0 <= d1 <= 9:
            dec_str = f"{w_int}.{d1}" + (str(d2) if d2 is not None and 0 <= d2 <= 9 else "")
            if (d2 is None or not (0 <= d2 <= 9)) and t3 in ("मिलियन", "मिल्यन", "million", "ملین", "बिलियन", "बिल्यन", "भिल्यन", "billion", "हजार", "हज़ार", "thousand"):
                found.add(_fmt_num(float(dec_str) * SCALE_WORDS[t3]))
                return " "
            found.add(dec_str)
            return " " if d2 is not None and 0 <= d2 <= 9 else f" {m.group(3) or ''} "
        return m.group(0)
    s = re.sub(r"(\S+)\s+(?:दशमलव|point)\s+(\S+)(?:\s+(\S+))?", _consume_dec, s_dec, flags=re.IGNORECASE)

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
                if sc_tok in ("करोड़", "करोड", "crore", "cr", "karod", "karor", "karud", "کروڑ", "लाख", "लाक", "lakh", "lac", "lacs", "لاکھ"):
                    # Keep crore/lakh base magnitude (e.g. "6,000 crore" -> 6000) unless followed by thousand (e.g. "1 lakh 25 thousand" -> 125000)
                    if sc_tok in ("लाख", "लाक", "lakh", "lac", "lacs", "لاکھ") and (j + 2) < len(tokens) and tokens[j + 2] in ("हजार", "हज़ार", "हाजा", "हजा", "thousand"):
                        total += cur * sc_val
                        cur = 0.0
                        consumed_scale = True
                        j += 1
                        ntok = tokens[j]
                        nval = float(ntok) if re.fullmatch(r"\d+(?:\.\d+)?", ntok) else WORD_TO_NUM.get(ntok)
                        if nval is not None:
                            cur = nval
                            j += 1
                            continue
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


def _detect_unit(hi_text, en_text="", num_str=None):
    hi = hi_text or ""
    en = en_text or ""
    combined = f"{hi} {en}"
    num_clean = str(num_str or "").strip()

    # 1. Exact year check: 4-digit year 1900..2099
    if num_clean.isdigit() and 1900 <= int(num_clean) <= 2099:
        if re.search(rf"(?:सन|साल|वर्ष|{MONTH_NAMES_RE})\s*{re.escape(num_clean)}|{re.escape(num_clean)}\s*(?:में|को|की|के|का|से|तक|ईस्वी|in\b|on\b)", combined, flags=re.IGNORECASE):
            return "YEAR"
        if 1900 <= int(num_clean) <= 1999 and not re.search(rf"(?:₹|rs|करोड़|crore|लाख|lakh|%|bps)\s*{re.escape(num_clean)}|{re.escape(num_clean)}\s*(?:करोड़|crore|लाख|lakh|%|bps|km|लोग|people)", combined, flags=re.IGNORECASE):
            return "YEAR"

    # 2. Day of month check: 1..31 adjacent to month name
    if num_clean.isdigit() and 1 <= int(num_clean) <= 31:
        if re.search(rf"(?:{re.escape(num_clean)}\s+{MONTH_NAMES_RE}|{MONTH_NAMES_RE}\s+{re.escape(num_clean)})", combined, flags=re.IGNORECASE):
            return "DAY_OF_MONTH"

    # 3. Local context window around num_str (or its spoken form) in hi/en
    tight_ctx = ""
    wide_ctx = ""
    if num_clean:
        spoken_variants = [re.escape(num_clean)]
        if num_clean == "1000000":
            spoken_variants.extend([r"1\s*million", r"1m\+?", r"दस\s*लाख", r"10\s*लाख", r"एक\s*मिलियन"])
        elif num_clean.isdigit():
            spoken_variants.append(re.escape(verbalize_int_hi(int(num_clean))))
        pat_num = "(?:" + "|".join(spoken_variants) + ")"
        for src in (hi, en):
            for m in re.finditer(pat_num, src, flags=re.IGNORECASE):
                tight_ctx += " " + src[max(0, m.start() - 4):min(len(src), m.end() + 14)]
                wide_ctx += " " + src[max(0, m.start() - 12):min(len(src), m.end() + 22)]

    for ctx in (tight_ctx.strip(), wide_ctx.strip()):
        if not ctx:
            continue
        for pat, unit in UNIT_PATTERNS:
            if re.search(pat, ctx, flags=re.IGNORECASE):
                return unit
    if not tight_ctx.strip() and not wide_ctx.strip():
        for pat, unit in UNIT_PATTERNS:
            if re.search(pat, combined, flags=re.IGNORECASE):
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
        tts_txt = (ph.get("tts_hi") or verbalize_hindi_text(hi_txt)).strip()
        # Extract explicit digit quantities and unit-paired spoken quantities from approved narration ONLY
        nums = parse_multilingual_numbers(hi_txt)
        for num_str in nums:
            # Skip standalone "1" if it came only from indefinite article "एक" without a unit/digit
            if num_str == "1" and not re.search(r"\b1\b|१|एक\s*(?:करोड़|लाख|हजार|मिलियन|प्रतिशत|%)", hi_txt):
                continue
            c_idx += 1
            unit = _detect_unit(hi_txt, en_txt, num_str=num_str)
            spoken_form = verbalize_number_hi(num_str, unit=unit)
            manifest.append({
                "claim_id": f"claim_{c_idx:02d}",
                "source_value": num_str,
                "normalized_value": float(num_str) if "." in num_str else int(num_str),
                "unit": unit,
                "source_evidence": default_ev[:180],
                "approved_spoken_form": spoken_form,
                "approved_spoken_text": hi_txt,
                "tts_spoken_text": tts_txt,
                "expected_visual_form": num_str,
                "sentence_id": s_idx,
                "audio_start_sec": ph.get("audio_start_sec"),
                "audio_end_sec": ph.get("audio_end_sec"),
                "materiality": "critical",
                "verification_status": "PENDING",
                "verification_verdict": "PENDING",
                "repair_history": [],
            })
    return manifest


def extract_numbers_with_units(text, en_text=""):
    """Extract normalized values paired with detected contextual units."""
    out = []
    for num_str in parse_multilingual_numbers(text):
        out.append({
            "value": num_str,
            "unit": _detect_unit(text, en_text, num_str=num_str),
        })
    return out


_NEGATION_RE = re.compile(
    r"(?:^|\s)(?:नहीं|नही|ना|मत|बिना|कभी\s+नहीं|असंभव|not|no|never|without|neither|nor)(?=\s|$|[।.,!?])",
    flags=re.IGNORECASE,
)


def has_negation_cue(text):
    """Detect whether text contains a negation cue."""
    return bool(_NEGATION_RE.search(str(text or "")))
