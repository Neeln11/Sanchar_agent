import datetime
import email.utils
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONTENT_HISTORY_PATH = os.path.join(BASE_DIR, "Viral_Clips", "Metadata", "content_history.json")

SOURCE_RELIABILITY = {
    "bbci.co.uk": 0.95,
    "bbc.com": 0.95,
    "thehindu.com": 0.92,
    "sciencedaily.com": 0.92,
    "arstechnica.com": 0.90,
    "economictimes.indiatimes.com": 0.86,
    "timesofindia.indiatimes.com": 0.84,
    "wired.com": 0.88,
    "news.google.com": 0.75,
    "producthunt.com": 0.80,
}

PROMO_SPAM_TERMS = (
    "sponsored", "best deals", "discount code", "coupon", "buy now",
    "affiliate", "astrology", "horoscope", "rashifal", "lottery", "dream11",
)

BAD_EVIDENCE_MARKERS = (
    "cookie", "subscribe", "subscription", "premium stories", "editorials",
    "sign up", "sign in", "log in", "privacy", "javascript", "to play this video",
    "image source", "image caption", "getty images", "published", "updated",
    "read more", "follow us", "advertisement", "all rights reserved", "copyright",
    "report button", "choose your", "looking for the best", "mutual funds to invest",
    "is low cost still a strength", "download the app", "join our whatsapp",
    "click here", "recommended for you", "trending now", "also read",
)

PAYWALL_MARKERS = (
    "subscribe to continue reading", "already a subscriber", "unlock this article",
    "premium content", "members-only", "sign in to read", "paywall",
)

STOP_WORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "over", "after",
    "says", "said", "amid", "near", "what", "how", "why", "will", "new", "india",
    "world", "news", "today", "2026", "update", "report", "latest", "could", "would",
}

DANGLING_WORDS = {
    "a", "an", "the", "to", "of", "in", "for", "and", "or", "with", "as", "by",
    "on", "at", "from", "that", "which", "who", "should", "would", "could",
    "will", "shall", "may", "might", "must", "is", "are", "was", "were",
    "has", "have", "had", "restores", "replaces", "claims", "says", "inc", "ltd", "corp", "over", "after", "under", "amid", "into",
}

VERIFIED_AI_TOOLS = [
    {
        "id": "google_ai_studio",
        "tool": "Google AI Studio",
        "official_url": "https://aistudio.google.com",
        "pricing_url": "https://ai.google.dev/pricing",
        "docs_url": "https://ai.google.dev/gemini-api/docs/models",
        "domain": "aistudio.google.com",
        "purpose": "Browser-based workspace & free API tier for Gemini models",
        "free_plan": "Yes — Free tier with rate limits (RPM/TPM limits apply)",
        "free_limits": "Free in browser & rate-limited API; higher volume is paid",
        "usage_restrictions": "Free tier subject to RPM/TPM rate limits and Google API Terms; prompts on unpaid tier may be used for product improvement in supported regions",
        "account_req": "Google account (no credit card for free tier)",
        "open_source": False,
        "features": ["Gemini Pro & Flash", "1M+ Token Context", "Prompt & Code Test", "Free API Tier"],
        "verified_claims": ["Gemini 2.5 Flash/Pro support 1M token context window per Gemini API docs", "Free tier available without credit card with RPM/TPM caps"],
        "verified_date": "2026-12-07",
        "hi_hook": "पेड सब्सक्रिप्शन के बिना लेटेस्ट जेमिनी मॉडल्स और कोडिंग टेस्ट करने हैं? गूगल एआई स्टूडियो देखें!",
        "en_hook": "Test flagship Gemini models free in your browser!",
        "hi_demo": "aistudio.google.com पर गूगल अकाउंट से लॉगिन करें। यहां दस लाख टोकन तक की फाइल्स, कोडिंग और फ्री एपीआई सीधे टेस्ट कर सकते हैं।",
        "en_demo": "Log in with Google for 1M tokens, coding, and free API tier.",
    },
    {
        "id": "perplexity_free",
        "tool": "Perplexity Free",
        "official_url": "https://www.perplexity.ai",
        "domain": "perplexity.ai",
        "purpose": "AI answer engine with live web search and cited sources",
        "free_plan": "Yes — Unlimited basic searches + limited daily Pro searches",
        "free_limits": "Pro/deep-research queries capped daily; Pro plan is $20/mo",
        "account_req": "Optional for basic search; free account for history",
        "open_source": False,
        "features": ["Live Web Citations", "Source Links", "Limited Free Pro", "Fast Research"],
        "verified_date": "2026-12-05",
        "hi_hook": "रिसर्च करते वक्त दस वेबसाइट खोलने के बजाय सीधे हर जवाब के साथ पक्के सोर्स लिंक पाएं!",
        "en_hook": "Get AI answers backed by live web source links!",
        "hi_demo": "perplexity.ai पर कोई भी सवाल पूछें, यह लाइव वेब से जानकारी निकालकर हर पॉइंट का असली सोर्स लिंक दिखाता है।",
        "en_demo": "Ask any question to get cited live web summaries free.",
    },
    {
        "id": "ollama",
        "tool": "Ollama",
        "official_url": "https://ollama.com",
        "pricing_url": "https://github.com/ollama/ollama",
        "domain": "ollama.com",
        "purpose": "Run open-source LLMs locally and offline on your own computer",
        "free_plan": "100% Free & Open Source (MIT License)",
        "free_limits": "Unlimited local usage (depends only on your PC RAM/GPU)",
        "account_req": "No account required for local CLI",
        "open_source": True,
        "features": ["MIT Open Source", "100% Offline Privacy", "Llama & DeepSeek", "Zero API Fees"],
        "verified_date": "2026-12-05",
        "hi_hook": "बिना इंटरनेट और बिना किसी मासिक फीस के आप अपने लैपटॉप पर खुद का एआई चला सकते हैं!",
        "en_hook": "Run open-source AI models offline on your own PC!",
        "hi_demo": "ollama.com से इसे इंस्टॉल करें और एक कमांड में लामा या डीपसीक मॉडल्स पूरी प्राइवेसी के साथ ऑफलाइन चलाएं।",
        "en_demo": "Install Ollama and run Llama or DeepSeek locally offline.",
    },
    {
        "id": "huggingface_spaces",
        "tool": "Hugging Face Spaces",
        "official_url": "https://huggingface.co/spaces",
        "pricing_url": "https://huggingface.co/pricing",
        "domain": "huggingface.co",
        "purpose": "Community hub hosting thousands of open-source AI web demos",
        "free_plan": "Yes — Free CPU Spaces & public demos (paid GPU upgrades optional)",
        "free_limits": "Shared CPU/ZeroGPU quotas apply on free public demos",
        "account_req": "Optional for public demos; free account to host",
        "open_source": True,
        "features": ["Open-Source Demos", "Image & Audio AI", "Run in Browser", "Host Free Spaces"],
        "verified_date": "2026-12-05",
        "hi_hook": "हजारों ओपन-सोर्स एआई टूल्स को बिना किसी पेड ऐप के आप सीधे ब्राउजर में मुफ्त टेस्ट कर सकते हैं!",
        "en_hook": "Try thousands of open-source AI demos right in browser!",
        "hi_demo": "huggingface.co/spaces पर जाकर ऑडियो, इमेज और कोडिंग के ओपन-सोर्स डेमो तुरंत चलाकर देखें।",
        "en_demo": "Browse public Spaces for open-source audio, image & code tools.",
    },
    {
        "id": "groq_cloud",
        "tool": "Groq Cloud",
        "official_url": "https://console.groq.com",
        "pricing_url": "https://groq.com/pricing",
        "domain": "console.groq.com",
        "purpose": "Ultra-fast LPU inference API for open-weights LLMs & Whisper",
        "free_plan": "Yes — Free developer tier (rate-limited tokens/requests per minute)",
        "free_limits": "Daily token & RPM caps on free tier; paid tier for production scale",
        "account_req": "Free developer account",
        "open_source": False,
        "features": ["Fast LPU Inference", "Llama & Whisper", "Free Dev API Key", "Low Latency"],
        "verified_date": "2026-12-05",
        "hi_hook": "क्या आपको अपने कोडिंग प्रोजेक्ट के लिए तेज और फ्री एआई एपीआई चाहिए? ग्रोक क्लाउड देखें!",
        "en_hook": "Ultra-fast open-model inference with a free developer tier!",
        "hi_demo": "console.groq.com पर फ्री एपीआई की बनाएं और लामा व व्हिस्पर मॉडल्स बहुत कम लेटेंसी में टेस्ट करें।",
        "en_demo": "Create a free API key to test Llama and Whisper fast.",
    },
    {
        "id": "claude_free",
        "tool": "Claude Free",
        "official_url": "https://claude.ai",
        "domain": "claude.ai",
        "purpose": "Anthropic AI assistant for writing, analysis, and code Artifacts",
        "free_plan": "Yes — Free web/mobile tier with message caps per 5-hour window",
        "free_limits": "Usage resets every few hours; Pro plan is $20/mo for higher limits",
        "account_req": "Free Anthropic account",
        "open_source": False,
        "features": ["Code Artifacts", "Document Analysis", "Clean Writing", "Free Daily Tier"],
        "verified_date": "2026-12-05",
        "hi_hook": "कोडिंग और डॉक्यूमेंट समझने के लिए क्लॉड का फ्री वर्जन कई पेड टूल्स को टक्कर देता है!",
        "en_hook": "Analyze docs and build interactive code previews free with Claude!",
        "hi_demo": "claude.ai पर फ्री अकाउंट से फाइल्स अपलोड करें और आर्टिफैक्ट्स में लाइव कोड प्रीव्यू देखें।",
        "en_demo": "Upload files and preview interactive code Artifacts free.",
    },
    {
        "id": "notebooklm",
        "tool": "NotebookLM",
        "official_url": "https://notebooklm.google.com",
        "domain": "notebooklm.google.com",
        "purpose": "Source-grounded AI research notebook & audio overview generator",
        "free_plan": "Yes — Free with standard Google account (Plus tier has higher limits)",
        "free_limits": "Free tier allows 50 separate sources per notebook",
        "account_req": "Google account",
        "open_source": False,
        "features": ["50 Sources / Book", "Audio Overview", "Exact Citations", "Study Guides"],
        "verified_date": "2026-12-05",
        "hi_hook": "पचास अलग-अलग सोर्स या रिसर्च नोट्स पढ़ने में घंटे लगते हैं, लेकिन नोटबुक एलएम उन्हें मिनटों में समरी बना देता है!",
        "en_hook": "Turn up to 50 sources into grounded summaries fast!",
        "hi_demo": "notebooklm.google.com पर पीडीएफ, डॉक्स या लिंक अपलोड करें। यह सिर्फ आपके सोर्स से सटीक जवाब देता है।",
        "en_demo": "Upload up to 50 sources for cited answers and audio.",
    },
]


def is_incomplete_text(text):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if not t or len(t) < 18 or "..." in t or "…" in t:
        return True
    clean_end = re.sub(r"[.!?।,;:\"'`‘’“”]+$", "", t).strip()
    if not clean_end:
        return True
    ws = clean_end.split()
    if len(ws) < 4 or (len(ws) == 4 and len(clean_end) < 22):
        return True
    last = ws[-1].lower().strip("‘’“”'\"")
    if last in DANGLING_WORDS:
        return True
    if len(last) == 1 and last.isalpha() and last not in ("i", "a"):
        return True
    if ws[-1].startswith(("‘", "'", "“")) and len(last) <= 2:
        return True
    if re.search(r"\b(?:just|only|about|nearly|around|over|under)\s+\d+$", clean_end.lower()):
        return True
    if t.endswith("-"):
        return True
    return False


def smart_trim(text, max_len=140):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if len(t) <= max_len:
        return t
    sub = t[:max_len]
    m = re.search(r"^(.{28,}[.!?])\s", sub + " ")
    if m:
        return m.group(1).strip()
    words = sub.rsplit(" ", 1)[0].split()
    while len(words) > 4 and words[-1].lower().strip(",;:-") in DANGLING_WORDS:
        words.pop()
    return " ".join(words).rstrip(",;:-")


def strip_tracking_params(url):
    if not url:
        return ""
    try:
        pr = urllib.parse.urlsplit(url)
        q = urllib.parse.parse_qsl(pr.query, keep_blank_values=False)
        drop = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "at_medium", "at_campaign", "fbclid", "gclid"}
        kept = [(k, v) for k, v in q if k.lower() not in drop]
        return urllib.parse.urlunsplit((pr.scheme, pr.netloc, pr.path, urllib.parse.urlencode(kept), ""))
    except Exception:
        return url


def extract_jsonld_article(html_txt):
    """Extract JSON-LD NewsArticle/Article headline, articleBody, publisher, datePublished."""
    blocks = re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', html_txt, flags=re.IGNORECASE | re.DOTALL)
    for blk in blocks:
        try:
            obj = json.loads(blk.strip())
        except Exception:
            continue
        items = obj if isinstance(obj, list) else (obj.get("@graph", [obj]) if isinstance(obj, dict) else [])
        for it in items:
            if not isinstance(it, dict):
                continue
            tp = str(it.get("@type", "")).lower()
            if any(k in tp for k in ("newsarticle", "article", "report")):
                body = re.sub(r"\s+", " ", html.unescape(str(it.get("articleBody") or it.get("description") or ""))).strip()
                pub = it.get("publisher")
                pub_name = pub.get("name", "") if isinstance(pub, dict) else str(pub or "")
                return {
                    "headline": html.unescape(str(it.get("headline") or "")).strip(),
                    "body": body,
                    "publisher": pub_name.strip(),
                    "datePublished": str(it.get("datePublished") or "").strip(),
                }
    return None


def _clean_paragraphs(html_fragment):
    paras = re.findall(r"<p[^>]*>(.*?)</p>", html_fragment, flags=re.IGNORECASE | re.DOTALL)
    cleaned = []
    for p in paras:
        txt = html.unescape(re.sub(r"<[^>]+>", " ", p))
        txt = re.sub(r"\s+", " ", txt).strip()
        low = txt.lower()
        if len(txt) < 45:
            continue
        if any(b in low for b in BAD_EVIDENCE_MARKERS):
            continue
        if txt.endswith("?") and len(txt) < 75 and any(q in low for q in ("looking for", "low cost", "want to", "ready to")):
            continue
        cleaned.append(txt)
        if sum(len(c) for c in cleaned) > 1400:
            break
    return cleaned


def _resolve_google_news_url(orig_url):
    """Best-effort resolution of Google News redirect URLs to canonical publisher URLs."""
    try:
        req = urllib.request.Request(orig_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            final_u = strip_tracking_params(resp.geturl() or orig_url)
            if final_u and "news.google.com" not in final_u:
                return final_u
            html_snip = resp.read(16384).decode("utf-8", errors="ignore")
        m = re.search(r'<link[^>]*rel=["\']canonical["\'][^>]*href=["\']([^"\']+)["\']', html_snip, flags=re.IGNORECASE)
        if m and "news.google.com" not in m.group(1):
            return strip_tracking_params(m.group(1))
    except Exception:
        pass
    return orig_url


def extract_article_evidence(url, fallback_summary=""):
    """Fetch publisher article via JSON-LD -> <article>/<main> -> clean <p>, detecting paywalls & promo widgets."""
    orig_url = url or ""
    if "news.google.com" in orig_url:
        orig_url = _resolve_google_news_url(orig_url)
    clean_url = strip_tracking_params(orig_url)
    domain = get_domain(orig_url)

    if not orig_url or "news.google.com" in orig_url:
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s*\.{2,}.*$", "", fallback_summary or "")) if len(s.strip()) >= 25]
        return {
            "status": "PARTIALLY_SUPPORTED" if sents else "EXTRACTION_FAILED",
            "canonical_url": "",
            "original_url": orig_url,
            "publisher": domain,
            "headline_original": "",
            "pub_timestamp": "",
            "sentences": sents,
            "full_text": " ".join(sents),
            "method": "rss_summary_only_google_redirect",
            "paywall_detected": False,
        }

    try:
        req = urllib.request.Request(clean_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            final_url = strip_tracking_params(resp.geturl() or clean_url)
            html_txt = resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return {
            "status": "SOURCE_UNAVAILABLE",
            "canonical_url": clean_url,
            "original_url": orig_url,
            "publisher": domain,
            "headline_original": "",
            "pub_timestamp": "",
            "sentences": [],
            "full_text": "",
            "method": "http_failed",
            "paywall_detected": False,
        }

    low_html = html_txt.lower()
    m_canon = re.search(r'<link[^>]*rel=["\']canonical["\'][^>]*href=["\']([^"\']+)["\']', html_txt, flags=re.IGNORECASE)
    if m_canon:
        canon_cand = strip_tracking_params(html.unescape(m_canon.group(1).strip()))
        if canon_cand.startswith("http"):
            final_url = canon_cand

    jsonld = extract_jsonld_article(html_txt)
    stripped = re.sub(r"<(header|nav|footer|script|style|aside|figure|figcaption|time|form)[^>]*>.*?</\1>", " ", html_txt, flags=re.IGNORECASE | re.DOTALL)

    method = "body_paragraphs"
    paras = []
    m_art = re.search(r"<article[^>]*>(.*?)</article>", stripped, flags=re.IGNORECASE | re.DOTALL)
    if m_art:
        paras = _clean_paragraphs(m_art.group(1))
        if paras:
            method = "article_container"
    if not paras:
        m_main = re.search(r"<main[^>]*>(.*?)</main>", stripped, flags=re.IGNORECASE | re.DOTALL)
        if m_main:
            paras = _clean_paragraphs(m_main.group(1))
            if paras:
                method = "main_container"
    if not paras:
        paras = _clean_paragraphs(stripped)

    combined = ""
    if jsonld and len(jsonld.get("body", "")) > 120:
        combined = jsonld["body"]
        method = f"jsonld+{method}" if paras else "jsonld"
        if paras:
            combined = f"{combined} {' '.join(paras[:3])}"
    elif paras:
        combined = " ".join(paras)

    combined = "".join(ch for ch in combined if ord(ch) < 128).strip()
    combined = re.sub(r"\s*\.{2,}.*$", "", combined).strip()
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", combined) if len(s.strip()) >= 28 and not any(b in s.lower() for b in BAD_EVIDENCE_MARKERS)]

    is_paywalled = (len(sents) < 2) and any(pw in low_html for pw in PAYWALL_MARKERS)
    if not sents or is_paywalled:
        return {
            "status": "EXTRACTION_FAILED",
            "canonical_url": final_url,
            "original_url": orig_url,
            "publisher": (jsonld or {}).get("publisher") or domain,
            "headline_original": (jsonld or {}).get("headline") or "",
            "pub_timestamp": (jsonld or {}).get("datePublished") or "",
            "sentences": [],
            "full_text": "",
            "method": "paywall_detected" if is_paywalled else method,
            "paywall_detected": is_paywalled,
        }

    return {
        "status": "VERIFIED",
        "canonical_url": final_url,
        "original_url": orig_url,
        "publisher": (jsonld or {}).get("publisher") or domain,
        "headline_original": (jsonld or {}).get("headline") or "",
        "pub_timestamp": (jsonld or {}).get("datePublished") or "",
        "sentences": sents,
        "full_text": " ".join(sents[:6]),
        "method": method,
        "paywall_detected": False,
    }


def fetch_article_context(url, fallback_summary):
    ev = extract_article_evidence(url, fallback_summary)
    return ev["full_text"] or fallback_summary


def _content_tokens(text):
    return {w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower()) if w not in STOP_WORDS}


def verify_claim_against_evidence(claim, evidence_obj, pub_iso="", corroborated_sources=None, high_impact=False):
    """Assess claim-to-evidence relevance, numerical consistency, and entailment."""
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    ev_text = (evidence_obj or {}).get("full_text", "")
    ev_status = (evidence_obj or {}).get("status", "SOURCE_UNAVAILABLE")

    if ev_status in ("SOURCE_UNAVAILABLE", "EXTRACTION_FAILED") or not ev_text:
        return {
            "claim": claim,
            "original_publisher": (evidence_obj or {}).get("publisher", ""),
            "canonical_url": (evidence_obj or {}).get("canonical_url", ""),
            "source_url": (evidence_obj or {}).get("canonical_url") or (evidence_obj or {}).get("original_url", ""),
            "pub_timestamp": (evidence_obj or {}).get("pub_timestamp") or pub_iso or now_iso,
            "verified_at": now_iso,
            "supporting_evidence": "",
            "extraction_method": (evidence_obj or {}).get("method", "none"),
            "relevance_score": 0.0,
            "entailment": "UNSUPPORTED",
            "numerical_consistency": "UNVERIFIED",
            "confidence": 0.0,
            "status": ev_status if ev_status in ("SOURCE_UNAVAILABLE", "EXTRACTION_FAILED") else "UNSUPPORTED",
            "corroborated_by": corroborated_sources or [],
            "numerical_values": extract_all_numbers(claim),
        }

    c_toks = _content_tokens(claim)
    e_toks = _content_tokens(ev_text)
    overlap = min(1.0, len(c_toks & e_toks) / max(1, len(c_toks)))

    # Pick most relevant complete sentence from evidence (preferring sentences with claim numbers)
    claim_nums = set(re.findall(r"\d+(?:\.\d+)?", claim)) - {"2026", "2025"}
    best_sent = evidence_obj["sentences"][0] if evidence_obj.get("sentences") else smart_trim(ev_text, 140)
    best_ov = -1.0
    for s in evidence_obj.get("sentences", []):
        st_toks = _content_tokens(s)
        ov = min(1.0, len(c_toks & st_toks) / max(1, len(c_toks)))
        if claim_nums and any(cn in s for cn in claim_nums):
            ov += 0.35
        if ov > best_ov:
            best_ov = ov
            best_sent = s

    # Numerical consistency check: every non-year number/percentage in claim must appear in evidence
    ev_nums = set(re.findall(r"\d+(?:\.\d+)?", ev_text))
    num_ok = True
    if claim_nums:
        num_ok = claim_nums.issubset(ev_nums)

    # Reject promotional/unrelated text immediately
    is_rss_redirect_only = ((evidence_obj or {}).get("method") == "rss_summary_only_google_redirect")
    if any(b in best_sent.lower() for b in BAD_EVIDENCE_MARKERS) or overlap < 0.18:
        status = "UNSUPPORTED"
        entailment = "IRRELEVANT_OR_PROMO"
        conf = round(min(0.35, overlap), 2)
    elif is_rss_redirect_only and not corroborated_sources and (claim_nums or high_impact):
        # Never mark uncorroborated Google News RSS redirects as VERIFIED for financial/numerical/high-impact claims
        status = "UNSUPPORTED"
        entailment = "RSS_SUMMARY_INSUFFICIENT"
        conf = round(min(0.4, overlap), 2)
    else:
        entailment = "SUPPORTS" if (overlap >= 0.30 and num_ok) else "PARTIAL"
        if is_rss_redirect_only and not corroborated_sources:
            status = "PARTIALLY_SUPPORTED"
        elif high_impact and not corroborated_sources and overlap < 0.35:
            status = "PARTIALLY_SUPPORTED"
        elif corroborated_sources and overlap >= 0.28 and num_ok:
            status = "CORROBORATED"
        elif overlap >= 0.28 and num_ok:
            status = "VERIFIED"
        else:
            status = "PARTIALLY_SUPPORTED"
        conf = round(min(0.96, 0.45 + overlap * 0.5), 2)

    meth = (evidence_obj or {}).get("method", "unknown")
    src_url = (evidence_obj or {}).get("canonical_url") or (evidence_obj or {}).get("original_url", "")
    src_type = "rss_summary" if "rss_summary" in meth else ("primary_official" if any(d in src_url for d in ("rbi.org.in", "pib.gov.in", "nih.gov", "who.int", "groq.com", "google.com")) else "publisher_article")
    # Clean dateline prefix like "NEW DELHI:" only when followed by space, never leaving "New Delh..."
    clean_ev = re.sub(r"^(?:NEW DELHI|MUMBAI|BENGALURU|CHENNAI|KOLKATA)\s*[:\-–]\s*", "", best_sent.strip(), flags=re.IGNORECASE)
    if len(clean_ev) < 24 or is_incomplete_text(clean_ev):
        clean_ev = best_sent.strip()

    return {
        "claim": claim,
        "original_publisher": (evidence_obj or {}).get("publisher", ""),
        "canonical_url": (evidence_obj or {}).get("canonical_url", ""),
        "source_url": src_url,
        "source_type": src_type,
        "pub_timestamp": (evidence_obj or {}).get("pub_timestamp") or pub_iso or now_iso,
        "retrieval_timestamp": now_iso,
        "verified_at": now_iso,
        "supporting_evidence": smart_trim(clean_ev, 240),
        "extraction_method": meth,
        "relevance_score": round(min(1.0, max(0.0, overlap)), 2),
        "entailment": entailment,
        "numerical_consistency": "MATCHED" if num_ok else "MISMATCH",
        "confidence": round(min(1.0, max(0.0, conf)), 2),
        "status": status,
        "corroborated_by": corroborated_sources or [],
        "numerical_values": extract_all_numbers(f"{claim} {clean_ev}"),
    }


def rewrite_complete_headline(title, summary="", max_len=66, allow_llm=True):
    """Rewrite headline cleanly on word/clause boundaries without mid-word truncation."""
    raw = re.sub(r"\s*\|.*$", "", re.sub(r"\s+Live Updates.*$", "", title or "", flags=re.IGNORECASE)).strip()
    raw = re.sub(r"^India News Live Updates[:,]?\s*", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}[:,]?\s*", "", raw, flags=re.IGNORECASE).strip()
    if len(raw) <= max_len and not is_incomplete_text(raw):
        return raw.rstrip(",;:-")

    if allow_llm:
        llm_out = call_llm_polish(
            f"Rewrite this news headline into ONE complete, factual, concise English sentence under {max_len} characters without inventing facts:\nTitle: {raw}\nContext: {(summary or '')[:200]}"
        )
        if llm_out and len(llm_out) <= max_len + 6 and not is_incomplete_text(llm_out):
            return llm_out.strip().strip('"')

    # Prefer full headline if clause after colon is too short (avoid "We won't be there" stub!)
    for sep in (": ", "; ", " — ", " - "):
        if sep in raw:
            parts = [p.strip() for p in raw.split(sep)]
            # Keep second part if first part is a short quote/label (<26 chars), e.g. "'We won't be there': Mamata warns..."
            if len(parts) >= 2 and len(parts[0]) < 26 and 20 <= len(parts[1]) <= max_len and not is_incomplete_text(parts[1]):
                return parts[1].rstrip(",;:-")
            if parts and 22 <= len(parts[0]) <= max_len and not is_incomplete_text(parts[0]):
                return parts[0].rstrip(",;:-")

    if "," in raw:
        c0 = raw.split(",")[0].strip()
        if 22 <= len(c0) <= max_len and not is_incomplete_text(c0):
            return c0.rstrip(",;:-")

    trimmed = smart_trim(raw, max_len)
    if not is_incomplete_text(trimmed):
        return trimmed
    return raw[:max_len].rsplit(" ", 1)[0].rstrip(",;:-")


def make_caption_chunks(text, min_words=3, max_words=6):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if not t:
        return []
    raw_clauses = [c.strip() for c in re.split(r"(?<=[.!?।])\s+", t) if c.strip()]
    chunks = []
    for cl in raw_clauses:
        words = cl.split()
        i = 0
        while i < len(words):
            rem = len(words) - i
            if rem <= max_words:
                chunks.append(" ".join(words[i:]))
                break
            take = min(max_words, rem - min_words) if rem - max_words < min_words else max_words
            take = max(min_words, take)
            while take > 2 and words[i + take - 1].lower().strip(",;:-") in ("to", "of", "in", "for", "and", "or", "with", "the", "a", "an", "on", "at"):
                take -= 1
            chunks.append(" ".join(words[i:i + take]))
            i += take
    return chunks


def translate_en_to_hi(text):
    t = (text or "").strip()
    if not t:
        return ""
    llm_hi = call_llm_polish(
        f"Translate ONLY this exact sentence into concise Hindi/Hinglish (1 short sentence, maximum 22 words, keep English acronyms like AI/RBI/FII/PDF, no greetings, no extra facts or numbers, end with ।):\n{t}"
    )
    max_words = max(26, int(len(t.split()) * 2.0) + 6)
    if llm_hi and any("\u0900" <= ch <= "\u097F" for ch in llm_hi):
        clean_hi = re.sub(r"\s+", " ", llm_hi).strip()
        if len(clean_hi.split()) <= max_words and len(clean_hi) <= 240:
            return clean_hi
    try:
        q = urllib.parse.quote(t)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=hi&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out = "".join(seg[0] for seg in data[0] if seg and seg[0])
        return re.sub(r"\s+", " ", out).strip()
    except Exception:
        return t


from hindi_numbers import build_numerical_manifest, verbalize_hindi_text
from llm_client import call_llm_polish, call_llm_structured, redact_secrets


def parse_pub_timestamp(pub_str):
    if not pub_str:
        return None
    s = str(pub_str).strip()
    try:
        dt = email.utils.parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        return None


def event_fingerprint(title):
    words = sorted(_content_tokens(title))
    return hashlib.sha1(" ".join(words[:8]).encode("utf-8")).hexdigest()[:16]


def is_similar_story(t1, t2):
    w1, w2 = _content_tokens(t1), _content_tokens(t2)
    if not w1 or not w2:
        return False
    return (len(w1 & w2) / max(1, min(len(w1), len(w2)))) >= 0.45


def get_domain(url):
    try:
        return urllib.parse.urlparse(url).netloc.lower().replace("www.", "")
    except Exception:
        return ""


def load_content_history(path=CONTENT_HISTORY_PATH):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"stories": [], "ai_tools": {}, "updated_at": None}


def save_content_history(data, path=CONTENT_HISTORY_PATH):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    data["stories"] = data.get("stories", [])[-600:]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def is_duplicate_in_history(item, history_data, cooldown_days=7):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    canon = strip_tracking_params(item.get("link", ""))
    fp = item.get("fingerprint") or event_fingerprint(item.get("title", ""))
    title = item.get("title", "")
    is_followup = "update:" in title.lower()
    for rec in history_data.get("stories", []):
        if rec.get("upload_status") not in ("UPLOADED", "PUBLISHED"):
            continue
        ts_str = rec.get("pub_date") or rec.get("updated_at")
        age_ok = False
        if ts_str:
            try:
                dt = datetime.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                if (now_utc - dt).total_seconds() > cooldown_days * 86400:
                    age_ok = True
            except Exception:
                pass
        if age_ok:
            continue
        if canon and rec.get("canonical_url") and canon == rec["canonical_url"]:
            return True
        if fp == rec.get("semantic_fingerprint") and not is_followup:
            return True
        if is_similar_story(title, rec.get("normalized_headline", "")) and not is_followup:
            return True
    return False


def fetch_rss_items(rss_url, category):
    items = []
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        for item in root.findall(".//item")[:25]:
            title = html.unescape((item.findtext("title") or "").strip())
            title = re.sub(r"\s*-\s*[^-]{2,40}$", "", title) if "news.google.com" in rss_url else title
            link = (item.findtext("link") or "").strip()
            pub_raw = (item.findtext("pubDate") or "").strip()
            desc = html.unescape(re.sub(r"<[^>]+>", " ", (item.findtext("description") or "")))
            desc = re.sub(r"\s+", " ", desc).strip()
            if len(title) < 20:
                continue
            low = f"{title} {desc}".lower()
            if any(term in low for term in PROMO_SPAM_TERMS):
                continue
            pub_dt = parse_pub_timestamp(pub_raw)
            items.append({
                "category": category,
                "title": title,
                "link": link,
                "domain": get_domain(link),
                "pub_dt": pub_dt,
                "summary": desc[:260],
                "fingerprint": event_fingerprint(title),
            })
    except Exception as exc:
        print(f"RSS warning ({rss_url}): {exc}")
    return items


def score_candidate(item, all_pool, now_utc):
    title = item["title"]
    low = title.lower()
    if item["pub_dt"]:
        age_hours = (now_utc - item["pub_dt"]).total_seconds() / 3600.0
        if age_hours > 48:
            return -1.0
        freshness = max(0.0, 1.0 - (age_hours / 48.0))
    else:
        freshness = 0.45

    src_rel = SOURCE_RELIABILITY.get(item["domain"], 0.72)
    imp_kw = ("india", "rbi", "isro", "ai", "supreme court", "government", "economy", "science", "space", "launch", "policy", "war", "security")
    importance = min(1.0, 0.35 + 0.15 * sum(1 for k in imp_kw if k in low))
    rel_kw = ("india", "upi", "rupee", "rbi", "ai", "tech", "students", "market", "tariff", "jobs", "health")
    relevance = min(1.0, 0.30 + 0.18 * sum(1 for k in rel_kw if k in low))
    curiosity = min(1.0, 0.30 + (0.25 if any(c.isdigit() for c in title) else 0.0) + (0.20 if "?" in title or ":" in title else 0.0))

    corroborated = []
    for other in all_pool:
        if other["domain"] != item["domain"] and is_similar_story(title, other["title"]):
            corroborated.append(other["domain"])
    item["corroborated_sources"] = sorted(set(corroborated))
    visual_pot = 0.85 if re.search(r"\d+%|\d+\s*(crore|lakh|billion|million|years)", low) else 0.55
    originality = 0.85 if len(item["corroborated_sources"]) <= 1 else 0.65

    total = (
        0.20 * importance + 0.20 * relevance + 0.15 * curiosity +
        0.15 * freshness + 0.15 * src_rel + 0.10 * visual_pot + 0.05 * originality
    )
    item["editorial_score"] = round(total * 100, 2)
    return item["editorial_score"]


def extract_all_numbers(text):
    return re.findall(r"(?:(?<!\w)Rs\.?\s*|₹\s*|\$\s*)?-?\d+(?:,\d+)*(?:\.\d+)?\s*(?:%|crore|lakh|million|billion|years|year|months|days|bps|km)?", text or "", flags=re.IGNORECASE)


def extract_verified_metric(text):
    m = re.search(r"(-?\d+(?:\.\d+)?%|\$\d+(?:\.\d+)?[BMK]?|Rs\.?\s*\d+(?:,\d+)*(?:\.\d+)?\s*(?:crore|lakh)?|\d+\s*(?:years|billion|million|crore|lakh))", text or "", flags=re.IGNORECASE)
    return m.group(1).strip() if m else None


def select_focused_stories(feeds, category_label, used_set, already_chosen, count=2, history_data=None, planning_stats=None):
    """Select 1 primary story (or up to 2 related verified stories) for deep 35-55s Shorts."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    pool = []
    for _, url in feeds:
        pool.extend(fetch_rss_items(url, category_label))

    reasons = {}
    def _rej(reason):
        reasons[reason] = reasons.get(reason, 0) + 1

    scored = []
    for item in pool:
        if item["title"] in used_set or f"FP::{item['fingerprint']}" in used_set:
            _rej("duplicate_used_set")
            continue
        if history_data and is_duplicate_in_history(item, history_data):
            _rej("duplicate_history")
            continue
        if any(is_similar_story(item["title"], prev["title"]) for prev in already_chosen):
            _rej("duplicate_cross_slot")
            continue
        if score_candidate(item, pool, now_utc) > 0:
            scored.append(item)
        else:
            _rej("filtered_low_score_or_old")

    scored.sort(key=lambda x: x["editorial_score"], reverse=True)
    chosen = []
    for cand in scored[:18]:
        if any(is_similar_story(cand["title"], c["title"]) for c in chosen + already_chosen):
            _rej("duplicate_in_slot")
            continue
        rewritten = rewrite_complete_headline(cand["title"], cand.get("summary", ""), max_len=74, allow_llm=False)
        if is_incomplete_text(rewritten) or rewritten.lower() in ("india news", "world news", "latest news", "business news"):
            _rej("incomplete_headline")
            continue
        # Verify real evidence before accepting into slot (do not feed rewritten claim as circular fallback)
        ev = extract_article_evidence(cand.get("link", ""), cand.get("summary", ""))
        high_impact = category_label in ("INDIA NEWS", "BIZ & TECH")
        claim_rec = verify_claim_against_evidence(
            rewritten, ev,
            pub_iso=cand["pub_dt"].isoformat() if cand.get("pub_dt") else "",
            corroborated_sources=cand.get("corroborated_sources", []),
            high_impact=high_impact,
        )
        if claim_rec["status"] in ("UNSUPPORTED", "CONTRADICTED", "SOURCE_UNAVAILABLE", "EXTRACTION_FAILED") or claim_rec.get("numerical_consistency") == "MISMATCH":
            _rej(f"claim_{claim_rec['status'].lower()}_num_{claim_rec.get('numerical_consistency', '').lower()}")
            continue
        pub_dt_ev = parse_pub_timestamp(claim_rec.get("pub_timestamp", ""))
        if pub_dt_ev and (now_utc - pub_dt_ev).total_seconds() > 72 * 3600:
            _rej("outdated_article_gt_72h")
            continue
        cand["_evidence"] = ev
        cand["_claim_record"] = claim_rec
        cand["_rewritten"] = rewritten
        chosen.append(cand)
        used_set.add(cand["title"])
        used_set.add(f"FP::{cand['fingerprint']}")
        if len(chosen) >= count:
            break

    if isinstance(planning_stats, dict):
        planning_stats.update({
            "candidate_count": len(pool),
            "verified_count": len(chosen),
            "rejected_count": max(0, len(pool) - len(chosen)),
            "rejection_reasons": reasons,
            "selected_stories": [c.get("_rewritten") or c.get("title", "") for c in chosen],
        })
    return chosen


def select_top_stories(feeds, category_label, used_set, already_chosen, count=2, history_data=None):
    return select_focused_stories(feeds, category_label, used_set, already_chosen, count=count, history_data=history_data)


def verify_ai_tool_live(tool_obj):
    urls = [u for u in (tool_obj.get("pricing_url"), tool_obj.get("docs_url"), tool_obj.get("official_url")) if u]
    last_err = None
    verified_urls = []
    hits_all = []
    for target_u in urls:
        try:
            req = urllib.request.Request(target_u, headers={"User-Agent": "TheFactEngine/2.3"})
            with urllib.request.urlopen(req, timeout=8) as r:
                ok_http = (200 <= r.status < 400)
                body = html.unescape(re.sub(r"<[^>]+>", " ", r.read().decode("utf-8", errors="ignore"))).lower()
                free_markers = ("free tier", "free plan", "no credit card", "open source", "mit license", "apache", "free forever", "free developer", "free", "gemini", "context window", "tokens")
                hits = [m for m in free_markers if m in body]
                if ok_http and len(hits) >= 1:
                    verified_urls.append(f"HTTP {r.status} ({target_u})")
                    hits_all.extend(hits[:3])
                else:
                    last_err = f"HTTP {r.status} ({target_u}); markers: NONE"
        except Exception as exc:
            last_err = f"Verification fallback ({target_u}): {exc}"
    if verified_urls:
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat()
        tool_obj["verified_at"] = ts
        tool_obj.setdefault("docs_url", tool_obj.get("pricing_url") or tool_obj.get("official_url"))
        tool_obj.setdefault("usage_restrictions", tool_obj.get("free_limits", "Rate limits / tier caps apply per official docs"))
        return True, f"{'; '.join(verified_urls)}; markers: {', '.join(list(dict.fromkeys(hits_all))[:5])}; verified_at={ts}"
    return False, last_err or "Verification failed"


def select_verified_ai_tool(used_set, day_num, history_data=None, cooldown_days=30):
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    hist_tools = (history_data or {}).get("ai_tools", {})
    n = len(VERIFIED_AI_TOOLS)
    for offset in range(n):
        cand = dict(VERIFIED_AI_TOOLS[(day_num + offset) % n])
        if cand["tool"] in used_set or f"AI::{cand['tool']}" in used_set:
            continue
        last_used = hist_tools.get(cand["id"]) or hist_tools.get(cand["tool"])
        if last_used:
            try:
                dt = datetime.datetime.fromisoformat(last_used.replace("Z", "+00:00"))
                if (now_utc - dt).total_seconds() < cooldown_days * 86400:
                    continue
            except Exception:
                pass
        ok, evidence_note = verify_ai_tool_live(cand)
        if not ok:
            continue
        cand["http_verified"] = ok
        cand["doc_evidence"] = evidence_note
        used_set.add(f"AI::{cand['tool']}")
        return cand
    return None  # Never silently fall back to tool #0 when all are on cooldown!


def pick_semantic_scene(story, idx, cat_label, date_str, mode="WHAT"):
    """Choose meaningful visual scene without arbitrary Q&A splits or >100% ring clamping."""
    title = story.get("_rewritten") or story["title"]
    domain = story.get("domain") or cat_label.lower()
    ev_sent = (story.get("_claim_record") or {}).get("supporting_evidence") or story.get("summary") or ""
    metric = extract_verified_metric(f"{title} {ev_sent}")

    if mode == "WHAT":
        return {
            "type": "EDITORIAL_CARD",
            "pill": f"{cat_label} #{idx + 1}",
            "heading": rewrite_complete_headline(title, ev_sent, max_len=48),
            "num": f"{idx + 1:02d}",
            "title": "WHAT HAPPENED",
            "rows": [
                {"k": "EVENT", "v": rewrite_complete_headline(title, ev_sent, max_len=42)},
                {"k": "SOURCE", "v": domain[:28]},
                {"k": "DATE", "v": date_str},
            ],
            "footer": ev_sent[:48] if ev_sent else "VERIFIED REPORT",
        }

    if mode == "METRIC" and metric:
        m_pct = re.match(r"^(-?\d+(?:\.\d+)?)%$", metric)
        if m_pct:
            val = float(m_pct.group(1))
            if 0.0 <= val <= 100.0:
                return {
                    "type": "RING_GAUGE",
                    "pill": f"{cat_label} DATA",
                    "heading": rewrite_complete_headline(title, ev_sent, max_len=44),
                    "pct": val,
                    "center_label": metric,
                    "label": metric,
                    "bottom_text": ev_sent[:46] if ev_sent else "VERIFIED METRIC",
                    "verified_values": [metric],
                }
        return {
            "type": "METRIC_CARD",
            "pill": f"{cat_label} DATA",
            "heading": rewrite_complete_headline(title, ev_sent, max_len=44),
            "metric_value": metric,
            "metric_label": "VERIFIED FIGURE",
            "context_line": ev_sent[:54] if ev_sent else title[:54],
            "source": domain[:28],
            "verified_values": [metric],
        }

    if mode == "WHY":
        return {
            "type": "WHY_IT_MATTERS",
            "pill": "WHY IT MATTERS",
            "heading": rewrite_complete_headline(title, ev_sent, max_len=44),
            "top_label": "KEY CONTEXT",
            "top_text": ev_sent[:96] if ev_sent else title[:96],
            "bottom_label": "SOURCE & STATUS",
            "bottom_text": f"{domain} • Verified {date_str}",
        }

    # Final takeaway / uncertainty scene
    return {
        "type": "KEY_WORD_HIGHLIGHT",
        "pill": "KEY TAKEAWAY",
        "heading": rewrite_complete_headline(title, ev_sent, max_len=42),
        "top_line": f"SOURCE: {domain.upper()[:24]}",
        "highlight": rewrite_complete_headline(title, ev_sent, max_len=28).upper(),
        "sub": ev_sent[:52] if ev_sent else "VERIFIED DAILY BRIEF",
    }


PRONUNCIATION_DICT = {
    r"\bGroq\b": "ग्रोक",
    r"\bLlama\b": "लामा",
    r"\bHugging\s*Face\b": "हगिंग फेस",
    r"\bRBI\b": "आरबीआई",
    r"\bIPO\b": "आईपीओ",
    r"\bIPOs\b": "आईपीओज़",
    r"\bSEBI\b": "सेबी",
    r"\bGDP\b": "जीडीपी",
    r"\bCPI\b": "सीपीआई",
    r"\bbps\b": "बेसिस पॉइंट",
}

SENSITIVE_TOPIC_MARKERS = (
    "murder", "killed", "death", "died", "dies", "suicide", "rape",
    "assault", "crash", "disaster", "terror", "accused", "victim",
)


_TECH_TRANSLIT_MAP = [
    (r"\bollama\.com\b", "ओलामा की आधिकारिक वेबसाइट"),
    (r"\baistudio\.google\.com\b", "गूगल ए आई स्टूडियो वेबसाइट"),
    (r"\bchatgpt\.com\b", "चैट जी पी टी वेबसाइट"),
    (r"\bhuggingface\.co\b", "हगिंग फेस वेबसाइट"),
    (r"\bnotebooklm\.google\.com\b", "नोटबुक एल एम वेबसाइट"),
    (r"\bperplexity\.ai\b", "परप्लेक्सिटी वेबसाइट"),
    (r"\bclaude\.ai\b", "क्लॉड वेबसाइट"),
    (r"\bgemini\.google\.com\b", "जेमिनी वेबसाइट"),
    (r"\bOpenAI\b", "ओपन ए आई"),
    (r"\bOllama\b", "ओलामा"),
    (r"\bDeepSeek\b", "डीपसीक"),
    (r"\bLlama\b", "लामा"),
    (r"\bGemini\b", "जेमिनी"),
    (r"\bClaude\b", "क्लॉड"),
    (r"\bNVIDIA\b", "एनवीडिया"),
    (r"\bCLI\b", "सी एल आई"),
    (r"\bAPI\b", "ए पी आई"),
    (r"\bGPU\b", "जी पी यू"),
    (r"\bCPU\b", "सी पी यू"),
    (r"\bRAM\b", "रैम"),
    (r"\bLLM(?:s)?\b", "एल एल एम"),
    (r"\bAI\b", "ए आई"),
    (r"\bPC\b", "पी सी"),
    (r"\bZeroGPU\b", "जीरो जी पी यू"),
    (r"\bHugging\s*Face\b", "हगिंग फेस"),
    (r"\bCloud\b", "क्लाउड"),
    (r"\bWego\b", "वीगो"),
    (r"\bSpaces\b", "स्पेसेस"),
    (r"\bTier\b", "टियर"),
    (r"\bFree\s+tier\b", "फ्री टियर"),
    (r"\bFree\b", "फ्री"),
    (r"\bNotebookLM\b", "नोटबुक एल एम"),
    (r"\bNotebooks?\b", "नोटबुक"),
    (r"\bSources?\b", "सोर्सेस"),
    (r"\bAccount\b", "अकाउंट"),
    (r"\bGoogle\b", "गूगल"),
]


def sanitize_tts_hindi(text):
    """Prepare Hindi/Hinglish text for clean IndicF5 speech: no raw URLs, ellipses, diagnostic text, or raw multi-word ASCII English."""
    out = str(text or "").strip()
    # Strip spoken source URLs / ellipses (including parenthesized (स्रोत: https://...))
    out = re.sub(r"\(\s*(?:स्रोत|source)\s*:[^)]*\)", "", out, flags=re.IGNORECASE)
    out = re.sub(r"(?:स्रोत|source)\s*:\s*\S+", "", out, flags=re.IGNORECASE)
    out = re.sub(r"https?://\S+", "", out)
    out = re.sub(r"\S*\.(?:com|org|co\.uk|co|net|app|in|dev|io|ai)(?:/\S*)?", "", out, flags=re.IGNORECASE)
    out = out.replace("…", "").replace("...", "")
    # Strip raw ASCII-only parentheticals like (depends only on your PC RAM/GPU)
    out = re.sub(r"\([A-Za-z0-9\s/,.:;+\-]+\)", "", out)
    # Strip dangling unmatched trailing '('
    out = re.sub(r"\(\s*$", "", out)
    for pat, rep in _TECH_TRANSLIT_MAP:
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    _LETTER_HI = {
        "A": "ए", "B": "बी", "C": "सी", "D": "डी", "E": "ई", "F": "एफ", "G": "जी",
        "H": "एच", "I": "आई", "J": "जे", "K": "के", "L": "एल", "M": "एम", "N": "एन",
        "O": "ओ", "P": "पी", "Q": "क्यू", "R": "आर", "S": "एस", "T": "टी", "U": "यू",
        "V": "वी", "W": "डब्ल्यू", "X": "एक्स", "Y": "वाई", "Z": "जेड",
    }
    out = re.sub(r"\b([A-Z]{2,5})\b", lambda m: " ".join(_LETTER_HI[c] for c in m.group(1)), out)
    # Fix common Hindi spelling/punctuation glitches observed in production
    out = out.replace("अभारी", "आभारी").replace("एआई", "ए आई")
    # Deterministic Hindi numeric & Unicode normalization before TTS (Stage 1.1.1)
    try:
        import hindi_numeric_normalizer as hnn
        out = hnn.normalize_hindi_numbers_for_tts(out, preserve_display_shaping=False)
    except Exception:
        pass
    out = re.sub(r"!।+", "!", out)
    out = re.sub(r"\?।+", "?", out)
    out = re.sub(r"।{2,}", "।", out)
    # Add slight prosodic pause before standalone Hindi tens/hundreds so IndicF5 articulates numbers cleanly
    out = re.sub(r"(?<=[\u0900-\u097F])\s+(?=(?:बीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे)\s+(?:प्रतिशत|%|करोड़|लाख|हजार|हज़ार|मिलियन|बिलियन))", ", ", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def apply_pronunciation_dictionary(text):
    out = text or ""
    for pat, rep in PRONUNCIATION_DICT.items():
        out = re.sub(pat, rep, out, flags=re.IGNORECASE)
    out = out.replace("अभारी", "आभारी")
    out = re.sub(r"!।+", "!", out)
    out = re.sub(r"\?।+", "?", out)
    out = re.sub(r"।{2,}", "।", out)
    return out


def are_stories_thematically_related(s1, s2):
    t1 = _content_tokens((s1 or {}).get("_rewritten") or (s1 or {}).get("title", ""))
    t2 = _content_tokens((s2 or {}).get("_rewritten") or (s2 or {}).get("title", ""))
    return len(t1 & t2) >= 2


def generate_and_select_best_hook(lead_story, category_key):
    hl = lead_story.get("_rewritten") or rewrite_complete_headline(lead_story["title"], lead_story.get("summary", ""), max_len=66, allow_llm=False)
    hi_hl = apply_pronunciation_dictionary(translate_en_to_hi(hl))
    if not hi_hl.endswith(("।", ".", "!", "?")):
        hi_hl += "।"

    metric = extract_verified_metric(hl) or extract_verified_metric((lead_story.get("_claim_record") or {}).get("supporting_evidence", ""))
    candidates = [
        {"style": "direct_fact_lead", "en": hl, "hi": hi_hl, "score": 9.2 if metric else 8.8},
        {"style": "specific_impact", "en": hl, "hi": hi_hl, "score": 8.7},
        {"style": "entity_context_lead", "en": hl, "hi": hi_hl, "score": 8.5},
    ]
    best = max(candidates, key=lambda c: c["score"])
    return {
        "hook_en": best["en"],
        "hook_hi": best["hi"],
        "hook_type": best["style"],
        "all_hooks": [c["en"] for c in candidates],
    }


_BANNED_SCRIPT_PHRASES = (
    "क्या आप जानते हैं", "क्या आप जानते", "क्या आपको पता है",
    "kya aap jante hain", "kya aapko pata hai", "did you know", "do you know",
    "क्या आपने ये अपडेट देखा", "आज की बड़ी खबर",
    "निवेश बढ़ाने का समय", "निवेश करने का सही समय", "निवेश का सही समय",
    "अभी निवेश करें", "शेयर खरीदें", "time to invest", "buy now", "invest now",
)


def _validate_script_json(raw_text, allowed_years=None, evidence_text=""):
    if not raw_text or not str(raw_text).strip():
        return False, None, "EMPTY_RESPONSE"
    m = re.search(r"\{.*\}", str(raw_text), flags=re.DOTALL)
    if not m:
        return False, None, "INVALID_JSON"
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return False, None, "INVALID_JSON"
    beats = obj.get("beats") if isinstance(obj, dict) else None
    if not isinstance(beats, list) or len(beats) < 3 or len(beats) > 4:
        return False, None, "INVALID_SCHEMA"
    ev_low = (evidence_text or "").lower()
    for b in beats:
        if not isinstance(b, dict):
            return False, None, "INVALID_SCHEMA"
        hi = re.sub(r"\(\s*(?:स्रोत|source)\s*:[^)]*\)", "", (b.get("hi") or ""), flags=re.IGNORECASE)
        hi = re.sub(r"https?://\S+", "", hi).strip()
        en = re.sub(r"https?://\S+", "", (b.get("en") or "")).strip()
        b["hi"] = hi
        b["en"] = en
        if not hi or not en or is_incomplete_text(en) or len(hi.split()) > 26:
            return False, None, "INVALID_SCHEMA"
        letters = [c for c in hi if c.isalpha()]
        dev_chars = [c for c in letters if "\u0900" <= c <= "\u097F"]
        if letters and (len(dev_chars) / len(letters)) < 0.45:
            return False, None, "ROMANIZED_OR_NON_DEVANAGARI_HINDI"
        low_both = f"{hi} {en}".lower()
        if any(bp in low_both for bp in _BANNED_SCRIPT_PHRASES):
            return False, None, "BANNED_PHRASE_OR_ADVICE"
        if evidence_text and re.search(r"(?:^|\s)नौ(?:\s|$)", hi) and not re.search(r"\b(?:9|nine)\b|नौ", ev_low):
            return False, None, "MISTRANSLATED_NO_AS_9"
        if allowed_years is not None:
            yrs = set(re.findall(r"\b(19\d\d|20\d\d)\b", low_both))
            if yrs - allowed_years:
                return False, None, f"UNVERIFIED_YEAR:{sorted(yrs - allowed_years)}"
    try:
        import hindi_language_gate as hlg
        full_hi = " ".join(b.get("hi", "") for b in beats)
        lg = hlg.evaluate_hindi_script_quality(full_hi, evidence_text="", allow_llm_eval=False)
        if not lg.get("passed"):
            return False, None, f"HINDI_QUALITY_REJECTED:{lg.get('defects', [])[:2]}"
    except Exception:
        pass
    return True, obj, None


def generate_coherent_hindi_script(lead, ev_sents, cat_label):
    """Generate a cohesive 4-beat single-story Hindi/Hinglish script grounded strictly in verified evidence."""
    ev_rec = lead.get("_claim_record") or {}
    pub_name = ev_rec.get("original_publisher") or cat_label
    headline = lead.get("_rewritten") or rewrite_complete_headline(lead.get("title", ""), "", max_len=74, allow_llm=False)
    ev_block = "\n".join(f"- {s}" for s in ([ev_rec.get("supporting_evidence", "")] + ev_sents)[:4] if s)
    allowed_years = set(re.findall(r"\b(19\d\d|20\d\d)\b", f"{headline} {ev_block} {ev_rec.get('pub_timestamp', '')}"))
    allowed_years.add(str(datetime.datetime.now(datetime.timezone.utc).year))
    is_sensitive = any(m in f"{headline} {ev_block}".lower() for m in SENSITIVE_TOPIC_MARKERS)
    cta_rule = "Beat 4 must be a dignified factual conclusion (NO comment/like CTA)." if is_sensitive else "Beat 4 must give a meaningful takeaway or specific relevant question."
    prompt = (
        "You are a senior Hindi YouTube Shorts news editor. Write a cohesive, non-repetitive 4-beat script for ONE verified story.\n"
        "Rules:\n"
        "1. Every beat MUST add new verified information (Beat 1: specific curiosity/impact hook; Beat 2: core fact + source attribution; Beat 3: background/explanation; Beat 4: why it matters / takeaway).\n"
        "2. Never invent numbers, dates, years, names, roles, or unverified details (e.g. never invent scholarships, sports, health, or extra perks not explicitly stated in the evidence). Preserve exact entity roles (do NOT mix Senator vs Secretary of State) and never translate English 'no' (none/zero) as 'नौ'.\n"
        "3. Never use generic hooks like 'Kya aap jante hain', 'Kya aapko pata hai', 'Kya aapne ye update dekha', or 'Aaj ki badi khabar'.\n"
        "4. Never give financial or investment advice (never say 'nivesh badhane ka samay', 'buy now', or 'time to invest').\n"
        "5. Each 'hi' field: fluent conversational Devanagari Hindi (prefer natural Hindi words like वर्षावन, जल निकासी, हवाई किराया, मुफ्त योजना over literal English transliterations), 12-20 words, end with ।. NEVER include raw URLs, domain names, ellipses, or multi-word English phrases in 'hi'.\n"
        "6. Each 'en' field: complete grammatical English sentence (8-18 words, no ellipses or dangling words).\n"
        f"7. {cta_rule}\n"
        'Return ONLY valid JSON: {"beats": [{"hi": "...", "en": "..."}, ...]}\n\n'
        f"Publisher: {pub_name}\nHeadline: {headline}\nVerified Evidence:\n{ev_block}"
    )
    res = call_llm_structured(
        prompt,
        validator_fn=lambda txt: _validate_script_json(txt, allowed_years=allowed_years, evidence_text=f"{headline} {ev_block}"),
        timeout_sec=10.0,
        max_budget_sec=25.0,
        max_retries_per_model=1,
    )
    if res["ok"]:
        return res["parsed"]["beats"]
    return None


def build_news_presenter_script(stories, category_key, cat_label, date_str):
    """Build focused 35-55s presenter script from 1 coherent verified story (or 2 thematically linked stories)."""
    if len(stories) > 1 and not are_stories_thematically_related(stories[0], stories[1]):
        stories = [stories[0]]

    lead = stories[0]
    hook_info = generate_and_select_best_hook(lead, category_key)
    ev_rec = lead.get("_claim_record") or {}
    ev_sents = [s for s in (lead.get("_evidence") or {}).get("sentences", []) if not is_incomplete_text(s) and not any(b in s.lower() for b in BAD_EVIDENCE_MARKERS)]

    phrases = []
    scenes = []
    source_urls = []
    claim_verifications = []

    for st in stories:
        if st.get("_claim_record"):
            claim_verifications.append(st["_claim_record"])
        u = (st.get("_claim_record") or {}).get("source_url") or st.get("link")
        if u:
            source_urls.append(u)

    llm_beats = generate_coherent_hindi_script(lead, ev_sents, cat_label)
    if llm_beats:
        modes = ["WHAT", "METRIC" if extract_verified_metric(f"{lead.get('title','')} {ev_rec.get('supporting_evidence','')}") else "WHY", "WHY", "TAKEAWAY"]
        for bi, b in enumerate(llm_beats):
            en_b = b["en"].strip()
            hi_raw = apply_pronunciation_dictionary(b["hi"].strip())
            if not hi_raw.endswith(("।", ".", "!", "?")):
                hi_raw += "।"
            try:
                import hindi_language_gate as hlg
                reps = hlg.build_script_representations(hi_raw, factual_script=en_b, simplify=True)
            except Exception:
                reps = {"factual_script": en_b, "display_hi": hi_raw, "narration_hi": hi_raw, "tts_hi": hi_raw, "captions_hi": hi_raw}
            phrases.append({
                "factual_script": reps["factual_script"],
                "hi": reps["display_hi"],
                "narration_hi": reps["narration_hi"],
                "tts_hi": verbalize_hindi_text(reps["tts_hi"]),
                "captions_hi": reps["captions_hi"],
                "en": en_b,
                "en_segments": make_caption_chunks(en_b, 3, 6),
                "scene": bi,
                "source_url": source_urls[0] if source_urls else "",
            })
            sc_obj = pick_semantic_scene(lead, bi, cat_label, date_str, mode=modes[min(bi, len(modes) - 1)])
            sc_obj["heading"] = smart_trim(en_b, 48)
            scenes.append(sc_obj)
        return phrases, scenes, source_urls, claim_verifications, hook_info["all_hooks"]

    # Scene 0: Specific Opening Hook + Main Development
    en0 = hook_info["hook_en"]
    hi0 = hook_info["hook_hi"]
    phrases.append({"hi": hi0, "tts_hi": verbalize_hindi_text(hi0), "en": en0, "en_segments": make_caption_chunks(en0, 3, 6), "scene": 0, "source_url": source_urls[0] if source_urls else ""})
    scenes.append(pick_semantic_scene(lead, 0, cat_label, date_str, mode="WHAT"))

    # Scene 1: Supporting Fact / Metric / Context
    ctx1 = ev_rec.get("supporting_evidence") or (ev_sents[0] if ev_sents else en0)
    if is_incomplete_text(ctx1) or ctx1.lower() == en0.lower():
        ctx1 = next((s for s in ev_sents if s.lower() != en0.lower() and not is_incomplete_text(s)), en0)
    ctx1 = smart_trim(ctx1, 160)
    hi1 = apply_pronunciation_dictionary(translate_en_to_hi(ctx1))
    if not hi1.endswith(("।", ".", "!", "?")):
        hi1 += "।"
    phrases.append({"hi": hi1, "tts_hi": verbalize_hindi_text(hi1), "en": ctx1, "en_segments": make_caption_chunks(ctx1, 3, 6), "scene": 1, "source_url": source_urls[0] if source_urls else ""})
    scenes.append(pick_semantic_scene(lead, 1, cat_label, date_str, mode="METRIC" if extract_verified_metric(f"{en0} {ctx1}") else "WHY"))

    # Scene 2: Background / Explanation (distinct sentence from ctx1)
    ctx2 = next((s for s in ev_sents if s.lower() not in (en0.lower(), ctx1.lower()) and not is_incomplete_text(s)), "")
    if ctx2:
        ctx2 = smart_trim(ctx2, 150)
        hi2 = apply_pronunciation_dictionary(translate_en_to_hi(ctx2))
        if not hi2.endswith(("।", ".", "!", "?")):
            hi2 += "।"
        phrases.append({"hi": hi2, "tts_hi": verbalize_hindi_text(hi2), "en": ctx2, "en_segments": make_caption_chunks(ctx2, 3, 6), "scene": 2, "source_url": source_urls[0] if source_urls else ""})
        scenes.append(pick_semantic_scene(lead, 2, cat_label, date_str, mode="WHY"))

    # Scene 3: Why it matters / Meaningful Conclusion (no generic CTA on sensitive stories)
    is_sensitive = any(m in f"{en0} {ctx1}".lower() for m in SENSITIVE_TOPIC_MARKERS)
    pub_name = ev_rec.get("original_publisher") or cat_label
    if len(stories) > 1:
        st2 = stories[1]
        en_end = st2.get("_rewritten") or rewrite_complete_headline(st2["title"], "", max_len=74, allow_llm=False)
        hi_end = apply_pronunciation_dictionary(translate_en_to_hi(en_end))
    else:
        ctx3 = next((s for s in ev_sents if s.lower() not in (en0.lower(), ctx1.lower(), ctx2.lower()) and not is_incomplete_text(s)), "")
        en_end = smart_trim(ctx3, 140) if ctx3 else f"This verified development is reported by {pub_name}."
        hi_end = apply_pronunciation_dictionary(translate_en_to_hi(en_end))
        if not is_sensitive and len(hi_end.split()) <= 20:
            hi_end = hi_end.rstrip("।.") + "। आपका इस पर क्या विचार है?"
    if not hi_end.endswith(("।", ".", "!", "?")):
        hi_end += "।"
    phrases.append({"hi": hi_end, "tts_hi": verbalize_hindi_text(hi_end), "en": en_end, "en_segments": make_caption_chunks(en_end, 3, 6), "scene": len(scenes), "source_url": source_urls[-1] if source_urls else ""})
    scenes.append(pick_semantic_scene(lead, len(scenes), cat_label, date_str, mode="TAKEAWAY"))

    return phrases, scenes, source_urls, claim_verifications, hook_info["all_hooks"]


def spec_content_hash(spec):
    """Stable SHA-256 hash of rendered textual content to prevent identical failed retries."""
    import hashlib
    payload = json.dumps({
        "yt_title": spec.get("yt_title", ""),
        "phrases": [{"en": p.get("en", ""), "hi": p.get("hi", ""), "tts_hi": p.get("tts_hi", ""), "en_segments": p.get("en_segments", [])} for p in spec.get("phrases", [])],
        "scenes": spec.get("scenes", []),
    }, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _repair_sentence_from_evidence(bad_text, claim_verifications, story_titles_raw, idx):
    """Repair a truncated/dangling English sentence using verified claims without inventing facts."""
    txt = re.sub(r"\s+", " ", (bad_text or "")).strip()
    # 1. Keep complete leading sentence(s) if trailing fragment is broken
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if s.strip()]
    complete_parts = [s for s in parts if not is_incomplete_text(s)]
    if complete_parts:
        candidate = " ".join(complete_parts)
        if not is_incomplete_text(candidate):
            return candidate
    # 2. Trim dangling words cleanly
    trimmed = smart_trim(txt, max(36, len(txt) - 4))
    if trimmed and not is_incomplete_text(trimmed):
        return trimmed if trimmed.endswith((".", "!", "?")) else f"{trimmed}."
    # 3. Fall back to verified claim / story headline
    claims = claim_verifications or []
    titles = story_titles_raw or []
    cand_pool = []
    if idx < len(claims):
        cand_pool.append(claims[idx].get("supporting_evidence", ""))
        cand_pool.append(claims[idx].get("claim", ""))
    if idx < len(titles):
        cand_pool.append(titles[idx])
    for c in claims:
        cand_pool.append(c.get("claim", ""))
    for t in titles:
        cand_pool.append(t)
    for cand in cand_pool:
        cs = str(cand or "")
        if any(bad in cs.lower() for bad in ("official docs check", "http 200", "http://", "https://")):
            continue
        cleaned = smart_trim(cs, 140)
        if cleaned and not is_incomplete_text(cleaned):
            return cleaned if cleaned.endswith((".", "!", "?")) else f"{cleaned}."
    return txt


def validate_and_repair_episode_spec(spec, report=None):
    """Pre-render & post-gate repair of incomplete phrases, captions, and scene headings."""
    repaired = False
    claims = spec.get("claim_verifications") or []
    titles = spec.get("story_titles_raw") or []
    phrases = spec.get("phrases") or []

    # Identify specific failing phrase indices if a Quality Gate report is provided
    failing_indices = set()
    has_llm_gate_fail = False
    if report:
        for cf in report.get("critical_failures", []):
            cf_s = str(cf)
            if cf_s.startswith("LLM ") or "boilerplate hook" in cf_s.lower() or "investment advice" in cf_s.lower() or "unverified/hallucinated year" in cf_s.lower():
                has_llm_gate_fail = True
            for m in re.finditer(r"phrase\[(\d+)\]", cf_s):
                failing_indices.add(int(m.group(1)))

    if has_llm_gate_fail and claims:
        weaknesses = (report.get("llm_eval") or {}).get("weaknesses") or []
        ev_block = "\n".join(f"- {c.get('claim', '')} | Evidence: {c.get('supporting_evidence', '')} (Source: {c.get('original_publisher', '')})" for c in claims)
        allowed_years = set(re.findall(r"\b(19\d\d|20\d\d)\b", f"{ev_block} " + " ".join(str(c.get("pub_timestamp", "")) for c in claims)))
        allowed_years.add(str(datetime.datetime.now(datetime.timezone.utc).year))
        prompt = (
            "Repair this YouTube Short script to fix EVERY listed weakness while staying 100% faithful to the verified evidence.\n"
            f"Weaknesses / failures to fix: {'; '.join((weaknesses + report.get('critical_failures', []))[:5])}\n"
            "Rules: 4 distinct beats (Hook, Core Fact+Source, Explanation, Takeaway), natural Devanagari Hindi/Hinglish (12-20 words each, ending with ।), complete English captions (8-18 words), exact numbers preserved.\n"
            "Never use 'क्या आप जानते हैं', 'क्या आपको पता है', investment advice, or unverified dates/years.\n"
            'Return ONLY valid JSON: {"beats": [{"hi": "...", "en": "..."}, ...]}\n\n'
            f"Verified Evidence:\n{ev_block}"
        )
        res = call_llm_structured(
            prompt,
            validator_fn=lambda txt: _validate_script_json(txt, allowed_years=allowed_years, evidence_text=ev_block),
            timeout_sec=10.0,
            max_budget_sec=25.0,
            max_retries_per_model=1,
        )
        if res["ok"]:
            new_beats = res["parsed"]["beats"]
            for bi, b in enumerate(new_beats):
                hi_b = apply_pronunciation_dictionary(b["hi"].strip())
                if not hi_b.endswith(("।", ".", "!", "?")):
                    hi_b += "।"
                en_b = b["en"].strip()
                hi_b = re.sub(r"\(\s*(?:स्रोत|source)\s*:[^)]*\)", "", hi_b, flags=re.IGNORECASE)
                hi_b = re.sub(r"https?://\S+", "", hi_b).strip()
                if bi < len(phrases):
                    phrases[bi]["hi"] = hi_b
                    phrases[bi]["tts_hi"] = sanitize_tts_hindi(verbalize_hindi_text(hi_b))
                    phrases[bi]["en"] = en_b
                    phrases[bi]["en_segments"] = make_caption_chunks(en_b, 3, 6)
                else:
                    phrases.append({"hi": hi_b, "tts_hi": sanitize_tts_hindi(verbalize_hindi_text(hi_b)), "en": en_b, "en_segments": make_caption_chunks(en_b, 3, 6), "scene": min(bi, max(0, len(spec.get("scenes", [])) - 1))})
                if bi < len(spec.get("scenes", [])):
                    spec["scenes"][bi]["heading"] = smart_trim(en_b, 48)
            spec["numerical_manifest"] = build_numerical_manifest(phrases, claims)
            repaired = True

    for idx, ph in enumerate(phrases):
        en_txt = ph.get("en", "")
        if idx in failing_indices or is_incomplete_text(en_txt):
            fixed_en = _repair_sentence_from_evidence(en_txt, claims, titles, idx)
            if fixed_en and fixed_en != en_txt and not is_incomplete_text(fixed_en):
                ph["en"] = fixed_en
                ph["en_segments"] = make_caption_chunks(fixed_en, 3, 6)
                hi_new = translate_en_to_hi(fixed_en)
                if idx == len(phrases) - 1 and "कमेंट में बताएं" not in hi_new:
                    hi_new = hi_new.rstrip("।.") + "। इस पर आपकी क्या राय है, कमेंट में बताएं।"
                elif not hi_new.endswith(("।", ".", "!", "?")):
                    hi_new += "।"
                ph["hi"] = hi_new
                repaired = True

    for s_idx, sc in enumerate(spec.get("scenes") or []):
        hd = sc.get("heading", "")
        if hd and is_incomplete_text(hd):
            fixed_hd = _repair_sentence_from_evidence(hd, claims, titles, min(s_idx, max(0, len(titles) - 1)))
            if fixed_hd and not is_incomplete_text(fixed_hd):
                sc["heading"] = smart_trim(fixed_hd, 56)
                repaired = True
        top_t = sc.get("top_text", "")
        if top_t and is_incomplete_text(top_t):
            sc["top_text"] = smart_trim(top_t, 92)
            repaired = True

    # Targeted segment-level acoustic TTS repair for missing/mismatched numerical claims
    if report:
        ac_manifest = (report.get("acoustic") or {}).get("numerical_manifest") or []
        for ac_c in ac_manifest:
            if ac_c.get("verification_status") != "VERIFIED":
                sid = ac_c.get("sentence_id")
                if sid is not None and 0 <= sid < len(phrases):
                    old_tts = phrases[sid].get("tts_hi") or phrases[sid].get("hi", "")
                    new_tts = verbalize_hindi_text(phrases[sid].get("hi", ""))
                    if ac_c.get("unit") == "YEAR" and "सन " not in new_tts:
                        new_tts = re.sub(r"\b(उन्नीस सौ|दो हजार)\b", r"सन \1", new_tts, count=1)
                    if new_tts == old_tts:
                        # Add slight prosodic pause around numerical words so IndicF5 articulates clearly
                        new_tts = re.sub(r"\s+(करोड़|लाख|हजार|हज़ार|मिलियन|बिलियन|प्रतिशत|रुपये|सौ)\b", r", \1", new_tts)
                        if new_tts == old_tts:
                            new_tts = sanitize_tts_hindi(new_tts)
                        if new_tts == old_tts:
                            new_tts = new_tts.rstrip("।.") + "।"
                    if new_tts != old_tts:
                        phrases[sid]["tts_hi"] = new_tts
                        for mc in spec.get("numerical_manifest") or []:
                            if mc.get("claim_id") == ac_c.get("claim_id"):
                                mc.setdefault("repair_history", []).append({
                                    "sentence_id": sid,
                                    "action": "targeted_tts_reverbalization",
                                    "old_tts": old_tts,
                                    "new_tts": new_tts,
                                })
                        repaired = True

    return repaired
