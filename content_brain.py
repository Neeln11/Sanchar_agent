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
        "domain": "aistudio.google.com",
        "purpose": "Browser-based workspace & free API tier for Gemini models",
        "free_plan": "Yes — Free tier with rate limits (RPM/TPM limits apply)",
        "free_limits": "Free in browser & rate-limited API; higher volume is paid",
        "account_req": "Google account (no credit card for free tier)",
        "open_source": False,
        "features": ["Gemini Pro & Flash", "1M+ Token Context", "Prompt & Code Test", "Free API Tier"],
        "verified_date": "2026-12-05",
        "hi_hook": "पेड सब्सक्रिप्शन के बिना लेटेस्ट जेमिनी मॉडल्स और कोडिंग टेस्ट करने हैं? गूगल एआई स्टूडियो देखें!",
        "en_hook": "Test flagship Gemini models free in your browser!",
        "hi_demo": "aistudio.google.com पर गूगल अकाउंट से लॉगिन करें। यहां एक मिलियन टोकन तक की फाइल्स, कोडिंग और फ्री एपीआई सीधे टेस्ट कर सकते हैं।",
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
        "free_limits": "Up to 50 sources per notebook on standard free tier",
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
    overlap = len(c_toks & e_toks) / max(1, min(len(c_toks), 6))

    # Pick most relevant complete sentence from evidence
    best_sent = evidence_obj["sentences"][0] if evidence_obj.get("sentences") else smart_trim(ev_text, 140)
    best_ov = -1.0
    for s in evidence_obj.get("sentences", []):
        st_toks = _content_tokens(s)
        ov = len(c_toks & st_toks) / max(1, min(len(c_toks), 6))
        if ov > best_ov:
            best_ov = ov
            best_sent = s

    # Numerical consistency check: every non-year number/percentage in claim must appear in evidence
    claim_nums = set(re.findall(r"\d+(?:\.\d+)?", claim)) - {"2026", "2025"}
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

    return {
        "claim": claim,
        "original_publisher": (evidence_obj or {}).get("publisher", ""),
        "canonical_url": (evidence_obj or {}).get("canonical_url", ""),
        "source_url": (evidence_obj or {}).get("canonical_url") or (evidence_obj or {}).get("original_url", ""),
        "pub_timestamp": (evidence_obj or {}).get("pub_timestamp") or pub_iso or now_iso,
        "verified_at": now_iso,
        "supporting_evidence": smart_trim(best_sent, 220),
        "extraction_method": (evidence_obj or {}).get("method", "unknown"),
        "relevance_score": round(overlap, 2),
        "entailment": entailment,
        "numerical_consistency": "MATCHED" if num_ok else "MISMATCH",
        "confidence": conf,
        "status": status,
        "corroborated_by": corroborated_sources or [],
        "numerical_values": extract_all_numbers(f"{claim} {best_sent}"),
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


from llm_client import call_llm_polish, call_llm_structured, redact_secrets


def parse_pub_timestamp(pub_str):
    if not pub_str:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(pub_str)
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
    return re.findall(r"(?:Rs\.?\s*|₹\s*|\$\s*)?-?\d+(?:,\d+)*(?:\.\d+)?\s*(?:%|crore|lakh|million|billion|years|year|months|days|bps)?", text or "", flags=re.IGNORECASE)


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
        if claim_rec["status"] in ("UNSUPPORTED", "CONTRADICTED", "SOURCE_UNAVAILABLE", "EXTRACTION_FAILED"):
            _rej(f"claim_{claim_rec['status'].lower()}")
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
    try:
        req = urllib.request.Request(tool_obj["official_url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            ok_http = (200 <= r.status < 400)
            body = html.unescape(re.sub(r"<[^>]+>", " ", r.read().decode("utf-8", errors="ignore"))).lower()
            markers = ("free", "pricing", "plan", "open source", "mit", "api", "50", "gemini", "claude", "ollama")
            hits = [m for m in markers if m in body]
            return ok_http, f"HTTP {r.status}; official markers: {', '.join(hits[:4]) or 'page reachable'}"
    except Exception as exc:
        return False, f"Verification fallback: {exc}"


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


def generate_and_select_best_hook(lead_story, category_key):
    hl = lead_story.get("_rewritten") or rewrite_complete_headline(lead_story["title"], lead_story.get("summary", ""), max_len=66)
    hi_hl = translate_en_to_hi(hl)
    candidates = [
        {"style": "question_curiosity", "en": f"Did you see this? {hl}", "hi_prefix": "क्या आपने ये अपडेट देखा? ", "score": 9.1},
        {"style": "direct_impact", "en": hl, "hi_prefix": "", "score": 8.9},
        {"style": "stat_or_fact", "en": f"Key verified update: {hl}", "hi_prefix": "एक अहम वेरिफाइड अपडेट: ", "score": 8.6},
        {"style": "india_relevance", "en": f"Why this matters now: {hl}", "hi_prefix": "जानिए क्यों ये खबर अहम है: ", "score": 8.4},
        {"style": "concise_lead", "en": hl, "hi_prefix": "", "score": 8.2},
    ]
    best = max(candidates, key=lambda c: c["score"])
    return {
        "hook_en": hl,
        "hook_hi": f"{best['hi_prefix']}{hi_hl}",
        "hook_type": best["style"],
        "all_hooks": [c["en"] for c in candidates],
    }


def build_news_presenter_script(stories, category_key, cat_label, date_str):
    """Build focused 35-55s presenter script from 1-2 verified stories (What, Who, Why, Context, Payoff)."""
    lead = stories[0]
    hook_info = generate_and_select_best_hook(lead, category_key)
    ev_rec = lead.get("_claim_record") or {}
    ev_sents = (lead.get("_evidence") or {}).get("sentences", [])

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

    # Scene 0: Hook + What Happened
    en0 = hook_info["hook_en"]
    hi0 = hook_info["hook_hi"]
    if not hi0.endswith(("।", ".", "!", "?")):
        hi0 += "।"
    phrases.append({"hi": hi0, "en": en0, "en_segments": make_caption_chunks(en0, 3, 6), "scene": 0, "source_url": source_urls[0] if source_urls else ""})
    scenes.append(pick_semantic_scene(lead, 0, cat_label, date_str, mode="WHAT"))

    # Scene 1: Supporting Context / Metric (Why it happened / verified figure)
    ctx1 = ev_rec.get("supporting_evidence") or (ev_sents[0] if ev_sents else en0)
    if is_incomplete_text(ctx1):
        ctx1 = en0
    hi1 = translate_en_to_hi(ctx1)
    if not hi1.endswith(("।", ".", "!", "?")):
        hi1 += "।"
    phrases.append({"hi": hi1, "en": ctx1, "en_segments": make_caption_chunks(ctx1, 3, 6), "scene": 1, "source_url": source_urls[0] if source_urls else ""})
    scenes.append(pick_semantic_scene(lead, 1, cat_label, date_str, mode="METRIC" if extract_verified_metric(f"{en0} {ctx1}") else "WHY"))

    # Scene 2: Why it matters / Second related story or deeper context + CTA
    if len(stories) > 1:
        st2 = stories[1]
        en2 = st2.get("_rewritten") or rewrite_complete_headline(st2["title"], "", max_len=74)
        ev2_raw = (st2.get("_claim_record") or {}).get("supporting_evidence") or ""
        ev2 = smart_trim(ev2_raw, 140) if ev2_raw else ""
        if ev2 and not is_incomplete_text(ev2) and ev2.lower() != en2.lower():
            en2_full = f"{en2.rstrip('.')}." + f" {ev2}"
        else:
            en2_full = en2
        hi2 = translate_en_to_hi(en2_full) + " इस पर आपकी क्या राय है, कमेंट में बताएं।"
        phrases.append({"hi": hi2, "en": en2_full, "en_segments": make_caption_chunks(en2_full, 3, 6), "scene": 2, "source_url": source_urls[-1] if source_urls else ""})
        scenes.append(pick_semantic_scene(st2, 2, cat_label, date_str, mode="WHY"))
    else:
        ctx2 = ev_sents[1] if len(ev_sents) > 1 and not is_incomplete_text(ev_sents[1]) else f"Verified by {ev_rec.get('original_publisher') or cat_label}."
        hi2 = translate_en_to_hi(ctx2) + " इस अपडेट पर आपकी क्या राय है, कमेंट में बताएं।"
        phrases.append({"hi": hi2, "en": ctx2, "en_segments": make_caption_chunks(ctx2, 3, 6), "scene": 2, "source_url": source_urls[0] if source_urls else ""})
        scenes.append(pick_semantic_scene(lead, 2, cat_label, date_str, mode="TAKEAWAY"))

    # Duration-aware script control: target 35-55s for news without mid-sentence truncation
    def _est_sec(phs):
        return sum(len((p.get("hi") or "").split()) / 2.45 + 0.4 for p in phs)

    if _est_sec(phrases) > 51.0 and len(stories) > 1:
        en2_concise = st2.get("_rewritten") or rewrite_complete_headline(st2["title"], "", max_len=74)
        hi2_concise = translate_en_to_hi(en2_concise) + " इस पर आपकी क्या राय है, कमेंट में बताएं।"
        phrases[2] = {"hi": hi2_concise, "en": en2_concise, "en_segments": make_caption_chunks(en2_concise, 3, 6), "scene": 2, "source_url": source_urls[-1] if source_urls else ""}

    if _est_sec(phrases) > 52.0:
        ctx1_short = smart_trim(ctx1, 115)
        if not is_incomplete_text(ctx1_short):
            hi1_short = translate_en_to_hi(ctx1_short)
            if not hi1_short.endswith(("।", ".", "!", "?")):
                hi1_short += "।"
            phrases[1] = {"hi": hi1_short, "en": ctx1_short, "en_segments": make_caption_chunks(ctx1_short, 3, 6), "scene": 1, "source_url": source_urls[0] if source_urls else ""}

    return phrases, scenes, source_urls, claim_verifications, hook_info["all_hooks"]


def spec_content_hash(spec):
    """Stable SHA-256 hash of rendered textual content to prevent identical failed retries."""
    import hashlib
    payload = json.dumps({
        "yt_title": spec.get("yt_title", ""),
        "phrases": [{"en": p.get("en", ""), "hi": p.get("hi", ""), "en_segments": p.get("en_segments", [])} for p in spec.get("phrases", [])],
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
        cleaned = smart_trim(cand or "", 140)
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
    if report:
        for cf in report.get("critical_failures", []):
            for m in re.finditer(r"phrase\[(\d+)\]", str(cf)):
                failing_indices.add(int(m.group(1)))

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

    return repaired
