"""
Stage 1.1.1 Deterministic Hindi Numeric & Unicode Normalizer.

Reuses hindi_numbers.py (verbalize_int_hi, verbalize_year_hi, verbalize_number_hi)
so every number passed to IndicF5 TTS is spoken in natural Indian-system Hindi words
(e.g., '146,000 वर्ष' -> 'एक लाख छियालीस हजार वर्ष'), with consistent Unicode
normalization across display_hi, tts_hi, and ASR comparison.
"""

import re
import unicodedata

import hindi_numbers as hn

# Unicode characters that frequently break TTS/ASR tokenization
_ZERO_WIDTH_RE = re.compile(r"[\u200B\u200C\u200D\u2060\uFEFF]")
_DASH_VARIANTS_RE = re.compile(r"[\u2010\u2011\u2012\u2013\u2014\u2015]")
_MINUS_SIGN = "\u2212"
_NBSP_RE = re.compile(r"[\u00A0\u2007\u202F]")

_UNIT_WORDS_HI = (
    (r"\bkm\b|किलोमीटर|\bkilometers?\b", "किलोमीटर"),
    (r"\bcm\b|सेंटीमीटर|\bcentimeters?\b", "सेंटीमीटर"),
    (r"\bmm\b|मिलीमीटर|\bmillimeters?\b", "मिलीमीटर"),
    (r"\bkg\b|किलोग्राम|\bkilograms?\b", "किलोग्राम"),
    (r"°\s*C\b|\bdegrees?\s+celsius\b", "डिग्री सेल्सियस"),
    (r"°\s*F\b|\bdegrees?\s+fahrenheit\b", "डिग्री फ़ारेनहाइट"),
    (r"\bbps\b", "बेसिस पॉइंट"),
)


def normalize_unicode_text(text, preserve_zwnj_for_display=False):
    """
    Normalize Unicode punctuation, non-breaking hyphens (U+2011), NBSP,
    and zero-width characters consistently across display/TTS/ASR layers.
    """
    s = str(text or "")
    s = unicodedata.normalize("NFC", s)
    s = _NBSP_RE.sub(" ", s)
    s = _DASH_VARIANTS_RE.sub("-", s)
    if preserve_zwnj_for_display:
        # Remove BOM/ZWSP/WJ but keep ZWNJ (U+200C) and ZWJ (U+200D) for Devanagari conjunct shaping
        s = re.sub(r"[\u200B\u2060\uFEFF]", "", s)
    else:
        s = _ZERO_WIDTH_RE.sub("", s)
    return re.sub(r"\s+", " ", s).strip()


def _digits_to_ascii(text):
    return str(text or "").translate(hn.DEVANAGARI_DIGITS).translate(hn.URDU_ARABIC_DIGITS)


def _clean_num_token(tok):
    return _digits_to_ascii(tok).replace(",", "").strip()


def _verbalize_signed_number(raw_num, unit=None):
    cleaned = _clean_num_token(raw_num)
    if not cleaned:
        return raw_num
    is_neg = False
    if cleaned.startswith("-") or cleaned.startswith(_MINUS_SIGN):
        is_neg = True
        cleaned = cleaned[1:].strip()
    if not re.fullmatch(r"\d+(?:\.\d+)?", cleaned):
        return raw_num
    spoken = hn.verbalize_number_hi(cleaned, unit=unit)
    return f"माइनस {spoken}" if is_neg else spoken


def normalize_hindi_numbers_for_tts(text, preserve_display_shaping=False):
    """
    Deterministically convert numeric expressions (Indian & international separators,
    integers, decimals, percentages, years/dates, currency, negative values, ranges,
    approximations, and common scientific units) into natural spoken Hindi words.
    """
    s = normalize_unicode_text(text, preserve_zwnj_for_display=preserve_display_shaping)
    # Convert Devanagari / Urdu-Arabic digits to ASCII for uniform parsing
    s = _digits_to_ascii(s)

    # 1. Approximations: ~146,000 or ≈ 56% -> लगभग 146,000 / लगभग 56%
    s = re.sub(r"[~≈]\s*(?=[\d\-−])", "लगभग ", s)

    # 2. Numeric ranges with hyphen (e.g., 10-20%, 10-20 प्रतिशत, 1990-1995, 14,000-15,000)
    def _rep_range(m):
        a, b, pct = m.group(1), m.group(2), m.group(3)
        ac = _clean_num_token(a)
        bc = _clean_num_token(b)
        is_yr_pair = (
            not pct
            and ac.isdigit() and bc.isdigit()
            and len(ac) == 4 and len(bc) == 4
            and 1100 <= int(ac) <= 2099 and 1100 <= int(bc) <= 2099
        )
        u = "YEAR" if is_yr_pair else None
        suffix = " प्रतिशत" if pct else ""
        return f"{_verbalize_signed_number(a, unit=u)} से {_verbalize_signed_number(b, unit=u)}{suffix}"

    s = re.sub(
        r"(?<!\w)(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*-\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)(\s*%)?(?!\w)",
        _rep_range,
        s,
    )

    # 3. Currency (INR & USD) with scale words
    s = re.sub(
        r"(?:₹|\bRs\.?|\bINR\b)\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(करोड़|crore|लाख|lakh|lac|हजार|thousand|मिलियन|million|बिलियन|billion)?",
        lambda m: (
            f"{_verbalize_signed_number(m.group(1))} "
            + (
                {"crore": "करोड़", "lakh": "लाख", "lac": "लाख", "thousand": "हजार", "million": "मिलियन", "billion": "बिलियन"}.get(
                    (m.group(2) or "").lower(), m.group(2) or ""
                )
            )
            + " रुपये"
        ).replace("  ", " ").strip(),
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"(?:\$|\bUSD\b)\s*(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(मिलियन|million|बिलियन|billion|हजार|thousand)?",
        lambda m: (
            f"{_verbalize_signed_number(m.group(1))} "
            + (
                {"thousand": "हजार", "million": "मिलियन", "billion": "बिलियन"}.get(
                    (m.group(2) or "").lower(), m.group(2) or ""
                )
            )
            + " डॉलर"
        ).replace("  ", " ").strip(),
        s,
        flags=re.IGNORECASE,
    )

    # 4. Percentages (including negative percentages like -5% or −5%)
    s = re.sub(
        r"([\-−]?\d{1,3}(?:,\d{2,3})+|\-?\−?\d+(?:\.\d+)?)\s*%",
        lambda m: f"{_verbalize_signed_number(m.group(1))} प्रतिशत",
        s,
    )

    # 5. Scientific / measurement units
    for pat, hi_unit in _UNIT_WORDS_HI:
        s = re.sub(
            rf"([\-−]?\d{{1,3}}(?:,\d{{2,3}})+|[\-−]?\d+(?:\.\d+)?)\s*(?:{pat})",
            lambda m, hu=hi_unit: f"{_verbalize_signed_number(m.group(1))} {hu}",
            s,
            flags=re.IGNORECASE,
        )

    # 6. Historical & modern years in explicit year/date context
    s = re.sub(
        rf"((?:सन|साल|वर्ष|{hn.MONTH_NAMES_RE})\s+)(\b(?:1[1-9]\d\d|20\d\d)\b)",
        lambda m: f"{m.group(1)}{hn.verbalize_year_hi(int(m.group(2)))}",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"\b(1[1-9]\d\d|20\d\d)\b(?=\s*(?:में|को|की|के|का|से|तक|ईस्वी|साल|वर्ष))",
        lambda m: hn.verbalize_year_hi(int(m.group(1))),
        s,
        flags=re.IGNORECASE,
    )
    # Bare 4-digit 19xx not part of a comma-grouped number
    s = re.sub(
        r"(?<![,\d.])\b(19\d\d)\b(?![,\d.])",
        lambda m: hn.verbalize_year_hi(int(m.group(1))),
        s,
    )

    # 7. Scale-paired numbers (e.g., '1.5 million' -> 'एक दशमलव पांच मिलियन', '1 million' -> 'दस लाख')
    s = re.sub(
        r"(?<![A-Za-z\d.])(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)\s*(million|मिलियन|billion|बिलियन|करोड़|लाख|हजार)\b",
        lambda m: (
            "दस लाख"
            if _clean_num_token(m.group(1)) == "1" and m.group(2).lower() in ("million", "मिलियन")
            else f"{_verbalize_signed_number(m.group(1))} "
            + {"million": "मिलियन", "billion": "बिलियन"}.get(m.group(2).lower(), m.group(2))
        ),
        s,
        flags=re.IGNORECASE,
    )

    # 8. Remaining negative or positive integers / decimals with Indian or international commas
    # e.g., '146,000 वर्ष' -> 'एक लाख छियालीस हजार वर्ष'
    s = re.sub(
        r"(?<![A-Za-z\d.])([\-−]?(?:\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?))\+?(?![A-Za-z\d.])",
        lambda m: _verbalize_signed_number(m.group(1)),
        s,
    )

    return re.sub(r"\s+", " ", s).strip()


def normalize_for_asr_comparison(text):
    """Consistent Unicode + digit normalization used before ASR comparison."""
    s = normalize_unicode_text(text, preserve_zwnj_for_display=False)
    s = _digits_to_ascii(s)
    return s


def has_unnormalized_digits(text):
    """Return True if raw ASCII/Devanagari/Urdu digits remain in a TTS-ready Hindi string."""
    return bool(re.search(r"[\d०-९۰-۹٠-٩]", str(text or "")))
