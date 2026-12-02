import argparse
import datetime
import html
import json
import os
import re
import subprocess
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
LOG_FILE = os.path.join(META_DIR, "daily_run.log")
HISTORY_FILE = os.path.join(META_DIR, "used_headlines.json")
os.makedirs(META_DIR, exist_ok=True)

ALL_TEMPLATES = [
    "UNMACHINE_GOLD", "NEWSROOM_TICKER", "CYBER_GRID", "NEON_WAVE", "EDITORIAL_CARDS", "MINIMAL_DARK",
    "AURORA_BLUE", "SOLAR_AMBER", "MATRIX_MINT", "COBALT_SLATE", "ROSE_QUARTZ",
    "VOLT_LIME", "OCEAN_DEPTH", "COPPER_TECH", "FROST_INDIGO", "CRIMSON_PULSE"
]

ANIM_MODES = [
    "SLIDE_LEFT", "ZOOM_IN", "SLIDE_UP", "SPLIT_WIPE", "DROP_BOUNCE",
    "PULSE_FLASH", "SLIDE_RIGHT", "SLIDE_DOWN", "ZOOM_OUT", "IRIS_CIRCLE"
]

# News Pillar 1 & 2 RSS sources (including X/Twitter trending updates via Google News X index)
NEWS_PILLAR_1_FEEDS = [
    ("WORLD NEWS", "http://feeds.bbci.co.uk/news/world/rss.xml", "hi-IN-SwaraNeural", "editorial"),
    ("X TRENDING", "https://news.google.com/rss/search?q=site:x.com+OR+%22on+X%22+world+news+when:2d&hl=en-IN&gl=IN&ceid=IN:en", "hi-IN-SwaraNeural", "editorial"),
    ("SCIENCE",    "https://www.sciencedaily.com/rss/all.xml", "hi-IN-SwaraNeural", "science"),
]

NEWS_PILLAR_2_FEEDS = [
    ("AI & TECH",  "https://www.wired.com/feed/tag/ai/latest/rss", "hi-IN-SwaraNeural", "science"),
    ("X AI BUZZ",  "https://news.google.com/rss/search?q=site:x.com+AI+tool+OR+model+launch+when:3d&hl=en-IN&gl=IN&ceid=IN:en", "hi-IN-SwaraNeural", "science"),
    ("ECONOMY",    "http://feeds.bbci.co.uk/news/business/rss.xml", "hi-IN-SwaraNeural", "psychology"),
    ("TECH & CS",  "https://feeds.arstechnica.com/arstechnica/technology-lab", "hi-IN-SwaraNeural", "editorial"),
]

# High-impact keywords the Smart Brain scores higher for Shorts engagement
VIRAL_KEYWORDS = {
    "ai": 5, "free": 5, "open-source": 5, "launch": 4, "breakthrough": 5,
    "google": 4, "openai": 4, "microsoft": 4, "apple": 4, "nvidia": 4,
    "india": 5, "global": 3, "billion": 4, "trillion": 4, "record": 4,
    "ban": 4, "warning": 4, "economy": 3, "market": 3, "space": 4,
    "nasa": 4, "chip": 4, "quantum": 4, "robot": 4, "crypto": 3, "2026": 3,
}

# Curated + rotating catalog of Free AI Tools in the market (Slot 3 every day)
FREE_AI_TOOLS_CATALOG = [
    {
        "tool": "GOOGLE AI STUDIO", "replaces": "CHATGPT PLUS RS 1999", "cost": "RS 0 FREE TIER",
        "where": "aistudio.google.com", "badge": "100% FREE IN BROWSER",
        "cards": [("GEMINI MODELS", "latest flagship AI"), ("LONG CONTEXT", "1M+ tokens free"), ("NO PAYWALL", "just Gmail login"), ("API READY", "build apps free")],
        "hi_hook": "आज भी लाखों लोग हर महीने दो हजार रुपये देकर एआई चैट यूज कर रहे हैं, जबकि गूगल एआई स्टूडियो बिल्कुल फ्री है!",
        "en_hook": "Millions pay Rs 2,000/mo, while Google AI Studio is 100% free!",
        "hi_body": "गूगल एआई स्टूडियो में आप लेटेस्ट जेमिनी मॉडल्स, कोडिंग, पीडीएफ एनालिसिस और प्रॉम्प्ट टेस्टिंग सीधे ब्राउजर में फ्री चला सकते हैं।",
        "en_body": "Run latest Gemini models, coding, and PDF analysis free in browser!",
    },
    {
        "tool": "NOTEBOOK LM", "replaces": "PAID RESEARCH APPS", "cost": "RS 0 WITH GMAIL",
        "where": "notebooklm.google", "badge": "50 PDFS -> 1 PODCAST",
        "cards": [("50 SOURCES", "PDFs, docs & links"), ("AUDIO OVERVIEW", "instant AI podcast"), ("ZERO HALLUCINATION", "cites exact page"), ("STUDY FAST", "notes & quizzes")],
        "hi_hook": "पचास भारी पीडीएफ या किताबें पढ़ने में हफ्ते लगते हैं, लेकिन गूगल का नोटबुक एलएम उन्हें मिनटों में पॉडकास्ट बना देता है!",
        "en_hook": "Google NotebookLM turns 50 PDFs into an audio podcast in minutes!",
        "hi_body": "बस अपने नोट्स, रिसर्च पेपर या यूट्यूब लिंक अपलोड करें और यह आपको सटीक जवाब, समरी और ऑडियो एक्सप्लेनर बिल्कुल मुफ्त देता है।",
        "en_body": "Upload PDFs or links for instant summaries and audio explainers at Rs 0!",
    },
    {
        "tool": "GROQ CLOUD", "replaces": "SLOW PAID APIS", "cost": "RS 0 FAST TIER",
        "where": "console.groq.com", "badge": "500+ TOKENS / SEC",
        "cards": [("ULTRA FAST", "instant AI replies"), ("LLAMA & WHISPER", "top open models"), ("FREE API KEY", "build bots fast"), ("VOICE TO TEXT", "Whisper large free")],
        "hi_hook": "अगर आपको पलक झपकते ही जवाब देने वाला एआई और फ्री एपीआई चाहिए, तो ग्रोक क्लाउड गेम चेंजर है!",
        "en_hook": "Need instant AI speed and a free API? Groq Cloud is a game changer!",
        "hi_body": "यहां लामा और व्हिस्पर जैसे ओपन-सोर्स मॉडल्स बिजली की रफ्तार से चलते हैं और डेवलपर्स के लिए फ्री टियर भी मिलता है।",
        "en_body": "Run Llama and Whisper at lightning speed with a free developer tier!",
    },
    {
        "tool": "OLLAMA LOCAL AI", "replaces": "CLOUD SUBSCRIPTIONS", "cost": "RS 0 OFFLINE AI",
        "where": "ollama.com", "badge": "100% PRIVATE OFFLINE",
        "cards": [("NO INTERNET", "runs on your PC"), ("ZERO FEES", "unlimited prompts"), ("FULL PRIVACY", "data stays local"), ("ONE COMMAND", "easy install")],
        "hi_hook": "क्या आप बिना इंटरनेट और बिना एक भी रुपया दिए अपने लैपटॉप पर खुद का चैटजीपीटी चलाना चाहते हैं?",
        "en_hook": "Want to run AI locally on your laptop with zero internet and Rs 0?",
        "hi_body": "ओलामा की मदद से आप डीपसीक, क्वेन और लामा जैसे पावरफुल एआई मॉडल्स एक कमांड में अपने कंप्यूटर पर ऑफलाइन चला सकते हैं।",
        "en_body": "Ollama runs DeepSeek, Qwen, and Llama offline on your PC in 1 command!",
    },
    {
        "tool": "PERPLEXITY FREE", "replaces": "SLOW SEARCHING", "cost": "RS 0 DAILY SEARCH",
        "where": "perplexity.ai", "badge": "REAL-TIME CITATIONS",
        "cards": [("LIVE WEB", "2026 real-time data"), ("SOURCE LINKS", "verified citations"), ("RESEARCH MODE", "deep topic answers"), ("NO ADS", "clean fast UI")],
        "hi_hook": "दस वेबसाइट खोलकर रिसर्च करने का समय गया, परप्लेक्सिटी एआई कुछ ही सेकंड में पक्के सोर्स के साथ जवाब देता है!",
        "en_hook": "Skip 10 browser tabs — Perplexity gives cited answers in seconds!",
        "hi_body": "स्टूडेंट्स, क्रिएटर्स और न्यूज रिसर्च के लिए यह फ्री में लाइव वेब डेटा और हर फैक्ट का डायरेक्ट लिंक दिखाता है।",
        "en_body": "Live web search with verified source links, completely free!",
    },
    {
        "tool": "HUGGING FACE", "replaces": "PAID AI PLAYGROUNDS", "cost": "RS 0 OPEN HUB",
        "where": "huggingface.co/spaces", "badge": "1000S OF FREE APPS",
        "cards": [("FREE SPACES", "try any AI live"), ("IMAGE & AUDIO", "open-source tools"), ("ZERO SETUP", "runs in browser"), ("COMMUNITY", "newest AI daily")],
        "hi_hook": "दुनिया का सबसे बड़ा फ्री एआई मार्केटप्लेस जहां हर दिन नए इमेज, ऑडियो और कोडिंग टूल्स मुफ्त टेस्ट कर सकते हैं!",
        "en_hook": "Test thousands of new image, audio, and coding AI tools free!",
        "hi_body": "हगिंग फेस स्पेसेस पर बिना किसी इंस्टॉलेशन या सब्सक्रिप्शन के हजारों ओपन-सोर्स एआई डेमो सीधे ब्राउजर में चलते हैं।",
        "en_body": "Hugging Face Spaces runs thousands of open-source AI demos in browser!",
    },
    {
        "tool": "GITHUB COPILOT FREE", "replaces": "PAID CODE EDITORS", "cost": "RS 0 FOR DEVS",
        "where": "github.com/copilot", "badge": "FREE IN VS CODE",
        "cards": [("AUTO COMPLETE", "smart code lines"), ("CHAT IN IDE", "fix bugs fast"), ("MULTI MODEL", "top AI models"), ("FREE TIER", "monthly quota free")],
        "hi_hook": "कोडिंग सीखने वालों और डेवलपर्स के लिए गिटहब कोपायलट अब वीएस कोड में बिल्कुल फ्री टियर के साथ आता है!",
        "en_hook": "GitHub Copilot now has a free tier directly inside VS Code!",
        "hi_body": "अब बिना क्रेडिट कार्ड के आप रियल-टाइम कोड सजेशन, बग फिक्सिंग और चैट असिस्टेंट का फायदा उठा सकते हैं।",
        "en_body": "Get AI code completion and bug fixes free without a credit card!",
    },
    {
        "tool": "GOOGLE COLAB", "replaces": "EXPENSIVE GPUS", "cost": "RS 0 CLOUD GPU",
        "where": "colab.research.google", "badge": "FREE T4 GPU",
        "cards": [("FREE GPU", "train ML models"), ("PYTHON READY", "zero install"), ("DRIVE SYNC", "save notebooks"), ("STUDENT BEST", "learn AI free")],
        "hi_hook": "महंगा जीपीयू लैपटॉप खरीदने की जरूरत नहीं, गूगल कोलाब आपको ब्राउजर में फ्री क्लाउड जीपीयू देता है!",
        "en_hook": "No expensive GPU needed — Google Colab gives free cloud GPUs!",
        "hi_body": "पायथन, मशीन लर्निंग और डेटा साइंस के प्रोजेक्ट्स बिना सेटअप के सीधे अपने गूगल अकाउंट से मुफ्त चलाएं।",
        "en_body": "Run Python and ML notebooks in the cloud with free GPU access!",
    },
]

# 3 videos/day posted immediately (no scheduling delay)
SLOT_OFFSETS_HOURS = [0.0, 0.0, 0.0]

def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def load_used():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    return set()

def save_used(used_set):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(list(used_set))[-800:], f, indent=2)

def fetch_candidates(rss_url, category, voice, bgm):
    items = []
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:12]:
            t_el = item.find("title")
            d_el = item.find("description")
            l_el = item.find("link")
            title = (t_el.text or "").strip() if t_el is not None else ""
            title = re.sub(r"\s+-\s+[^-]{2,30}$", "", title).strip()
            desc = re.sub(r"<[^>]+>", "", (d_el.text or "")).strip() if d_el is not None else ""
            desc = re.sub(r"\s+", " ", desc)[:400]
            link = (l_el.text or "").strip() if l_el is not None else ""
            if title:
                items.append({
                    "category": category, "title": title, "summary": desc,
                    "link": link, "voice": voice, "bgm": bgm
                })
    except Exception as e:
        log(f"RSS fetch warning ({rss_url}): {e}")
    return items

def fetch_full_article_text(url, fallback_summary):
    if not url or "news.google.com" in url or "x.com/" in url:
        return fallback_summary
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            html_txt = resp.read().decode("utf-8", errors="ignore")
        html_txt = re.sub(r"<(header|nav|footer|script|style|aside)[^>]*>.*?</\1>", " ", html_txt, flags=re.IGNORECASE | re.DOTALL)
        paras = re.findall(r"<p[^>]*>(.*?)</p>", html_txt, flags=re.IGNORECASE | re.DOTALL)
        cleaned = []
        for p in paras:
            txt = html.unescape(re.sub(r"<[^>]+>", "", p))
            txt = re.sub(r"\s+", " ", txt).strip()
            if len(txt) >= 55 and not any(bad in txt.lower() for bad in ("cookie", "subscribe", "sign up", "privacy policy", "copyright", "skip to content", "bbc homepage", "your account", "enable javascript", "to play this video")):
                cleaned.append(txt)
            if sum(len(c) for c in cleaned) > 1600:
                break
        if len(cleaned) >= 2:
            return " ".join(cleaned)[:1800]
    except Exception:
        pass
    return fallback_summary

def translate_en_to_hi(text):
    clean = re.sub(r"[\"'()\[\]]+", "", re.sub(r"\s+", " ", text or "")).strip()
    if not clean:
        return ""
    try:
        q = urllib.parse.quote(clean[:320])
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=hi&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        hi = "".join(seg[0] for seg in data[0] if seg and seg[0]).strip()
        for formal, natural in [
            ("अर्थव्यवस्था", "बिज़नेस"),
            ("कृत्रिम बुद्धिमत्ता", "एआई"),
            ("मुख्य कार्यकारी अधिकारी", "सीईओ"),
            ("प्रौद्योगिकी", "टेक्नोलॉजी"),
            ("अद्यतन", "अपडेट"),
        ]:
            hi = hi.replace(formal, natural)
        return hi or clean
    except Exception:
        return clean

def score_story(item, used_set):
    title = item["title"]
    title_l = title.lower()
    if title in used_set:
        return -999
    score = 0
    for kw, pts in VIRAL_KEYWORDS.items():
        if kw in title_l:
            score += pts
    if 32 <= len(title) <= 95:
        score += 4
    if len(item["summary"]) >= 90:
        score += 3
    if title.endswith("...") or title.endswith("1.") or len(title) > 140:
        score -= 10
    if item.get("link") and "x.com" not in item["link"] and "news.google.com" not in item["link"]:
        score += 4
    return score

def pick_best_news(feeds, fallback_cat, fallback_title, used_set):
    pool = []
    for cat, rss, voice, bgm in feeds:
        pool.extend(fetch_candidates(rss, cat, voice, bgm))
    pool = [p for p in pool if p["title"] not in used_set]
    if not pool:
        return {
            "category": fallback_cat,
            "title": fallback_title,
            "summary": "Major global developments and technology shifts today.",
            "link": "",
            "voice": "hi-IN-SwaraNeural",
            "bgm": "editorial",
        }
    best = max(pool, key=lambda x: score_story(x, used_set))
    best["full_text"] = fetch_full_article_text(best.get("link", ""), best["summary"])
    used_set.add(best["title"])
    return best

def pick_free_ai_tool(used_set, day_num):
    for tool in FREE_AI_TOOLS_CATALOG:
        key = f"TOOL::{tool['tool']}"
        if key not in used_set:
            used_set.add(key)
            return tool
    return FREE_AI_TOOLS_CATALOG[day_num % len(FREE_AI_TOOLS_CATALOG)]

def extract_story_details(title, full_text):
    raw = re.sub(r"\s+", " ", (full_text or title)).strip()
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw) if len(s.strip()) >= 30 and not s.strip().endswith("...")]
    if not sents:
        sents = [title]
    # Extract real capitalized terms / numbers from the story for accurate cards
    nums = re.findall(r"(?:\$?\d[\d,\.]*\s*(?:%|billion|million|trillion|x|X|hours|years|km|GB|TB|Rs)?)", raw)
    nums = [n.strip() for n in nums if len(n.strip()) >= 2][:2]
    words = re.findall(r"\b[A-Z][A-Za-z0-9\-]{2,14}\b", f"{title} {raw}")
    seen_w = []
    for w in words:
        if w.upper() not in ("THE", "AND", "FOR", "WITH", "THAT", "THIS", "FROM", "WHAT", "TODAY") and w.upper() not in [x.upper() for x in seen_w]:
            seen_w.append(w.upper())
        if len(seen_w) >= 4:
            break
    while len(seen_w) < 4:
        seen_w.append(["GLOBAL", "IMPACT", "2026", "UPDATE"][len(seen_w)])
    return sents[:4], seen_w[:4], nums

def build_news_scenes(slot_idx, category, title, sents, entities, nums, date_str):
    short = "".join(ch for ch in title if ord(ch) < 128).strip()[:36].upper() or f"{category} UPDATE"
    key_stat = nums[0].upper() if nums else "BREAKING"
    s1 = sents[0][:34] if len(sents) > 0 else short[:34]
    s2 = sents[1][:34] if len(sents) > 1 else f"Key {category.lower()} shift"
    s3 = sents[2][:34] if len(sents) > 2 else f"Updated {date_str}"

    s_spec = {
        "type": "SPEC_TABLE", "pill": f"{category} BRIEF", "heading": short[:32],
        "watermark": f"0{slot_idx+1}", "hero": entities[0][:18],
        "rows": [
            {"k": "KEY FACT", "v": key_stat[:24]},
            {"k": "FOCUS", "v": f"{entities[0]} & {entities[1]}"[:24]},
            {"k": "DATE", "v": date_str}
        ],
        "badge": f"{category} 2026"[:22]
    }
    s_time = {
        "type": "TIMELINE", "pill": "FULL STORY", "heading": "COMPLETE BREAKDOWN",
        "steps": [
            {"title": "1. WHAT HAPPENED", "desc": s1, "color": [250, 204, 21]},
            {"title": "2. KEY DETAIL", "desc": s2, "color": [56, 189, 248]},
            {"title": "3. REAL IMPACT", "desc": s3, "color": [16, 185, 129]},
        ]
    }
    s_grid = {
        "type": "GRID_2X2", "pill": "KEY HIGHLIGHTS", "heading": "4 THINGS TO KNOW",
        "cards": [
            {"title": entities[0][:14], "sub": "main focus"},
            {"title": entities[1][:14], "sub": "key player"},
            {"title": entities[2][:14], "sub": key_stat[:18]},
            {"title": entities[3][:14], "sub": date_str}
        ]
    }
    s_wave = {
        "type": "WAVEFORM_STAT", "pill": "KEY TAKEAWAY", "heading": short[:30],
        "stat_badge": key_stat[:18], "bottom_text": s2[:34]
    }
    s_head = {
        "type": "HEADLINE_CARD", "pill": category, "heading": short[:32],
        "center_stat": key_stat[:10], "sub_line_1": s1[:34], "sub_line_2": s3[:38]
    }
    s_steps = {
        "type": "STEP_CARDS", "pill": "KEY POINTS", "heading": "3 THINGS THAT MATTER",
        "items": [
            {"title": entities[0][:24], "desc": s1[:32]},
            {"title": entities[1][:24], "desc": s2[:32]},
            {"title": "TAKEAWAY", "desc": s3[:32]},
        ]
    }
    s_gauge = {
        "type": "RADIAL_GAUGE", "pill": category, "heading": "TREND SIGNAL",
        "percent": 82 + (slot_idx * 7) % 15, "center_val": key_stat[:10], "bottom_text": s1[:34]
    }
    s_vbars = {
        "type": "VERTICAL_BARS", "pill": f"{category} COMPARISON", "heading": short[:30],
        "cols": [
            {"label": "PREVIOUS", "val": "OLD PACE", "ratio": 0.38, "color": [226, 232, 240]},
            {"label": entities[0][:12], "val": key_stat[:12], "ratio": 0.88, "color": [250, 204, 21]}
        ],
        "bottom_text": s2[:34]
    }
    s_curve = {
        "type": "LINE_CURVE", "pill": "TREND CURVE", "heading": f"{entities[0][:18]} MOMENTUM",
        "x_labels": ["BEFORE", "SHIFT", date_str[:6]], "bottom_text": s3[:34]
    }
    s_area = {
        "type": "AREA_CHART", "pill": "GROWTH AREA", "heading": f"{entities[0][:18]} ADOPTION",
        "bottom_text": s1[:34]
    }
    s_mline = {
        "type": "MULTI_LINE", "pill": "COMPARE CURVES", "heading": "OLD VS NEW PACE",
        "l1": "BEFORE", "l2": entities[0][:14]
    }
    s_funnel = {
        "type": "FUNNEL_CHART", "pill": "IMPACT FUNNEL", "heading": "HOW IT SCALES",
        "stages": [(entities[0][:18], "TRIGGER"), (entities[1][:18], "ADOPTION"), (category[:18], date_str)]
    }
    s_trio = {
        "type": "STAT_TRIO", "pill": "3 KEY STATS", "heading": "BY THE NUMBERS",
        "stats": [(key_stat[:8], entities[0][:12]), ("02", entities[1][:12]), ("2026", "VERIFIED")]
    }
    s_check = {
        "type": "CHECKLIST_ANIM", "pill": "VERIFIED FACTS", "heading": "KEY TAKEAWAYS",
        "items": [s1[:28], s2[:28], s3[:28], f"Updated {date_str}"]
    }
    s_rank = {
        "type": "RANKING_LEADERBOARD", "pill": "TOP FACTORS", "heading": "KEY DRIVERS",
        "ranks": [(entities[0][:22], 0.92), (entities[1][:22], 0.72), (entities[2][:22], 0.50)]
    }
    s_road = {
        "type": "MILESTONE_ROADMAP", "pill": "TIMELINE", "heading": "HOW IT EVOLVED",
        "nodes": ["BEFORE", entities[0][:12], date_str[:6]], "bottom_text": s2[:34]
    }
    s_quote = {
        "type": "QUOTE_CARD", "pill": "KEY INSIGHT", "heading": short[:30],
        "line1": s1[:30], "line2": s2[:32], "source": f"{category} • {date_str}"
    }
    day_seed = datetime.datetime.now().timetuple().tm_yday + slot_idx
    combos = [
        [s_spec, s_time, s_vbars, s_grid, s_wave],
        [s_head, s_steps, s_curve, s_trio, s_check],
        [s_area, s_rank, s_quote, s_road, s_gauge],
        [s_mline, s_funnel, s_check, s_vbars, s_head],
        [s_trio, s_spec, s_area, s_steps, s_road],
    ]
    return combos[day_seed % len(combos)]

def build_news_episode(slot_idx, story, template, date_str, date_compact):
    cat = story["category"]
    clean_title = "".join(ch for ch in story["title"] if ord(ch) < 128).strip()[:80] or f"Top {cat} Update"
    full_text = story.get("full_text") or story["summary"] or clean_title
    sents, entities, nums = extract_story_details(clean_title, full_text)

    en_0 = f"Today {date_str} {cat} update: {clean_title}."
    en_1 = sents[0][:220]
    en_2 = sents[1][:220] if len(sents) > 1 else f"This development around {entities[0]} and {entities[1]} is gaining major attention."
    en_3 = sents[2][:220] if len(sents) > 2 else f"Because of this shift, {cat.lower()} experts expect big changes ahead."
    en_4 = sents[3][:200] if len(sents) > 3 else f"Key takeaway for {date_str}: stay updated on {entities[0]} and subscribe to The Fact Engine."

    hi_0 = translate_en_to_hi(en_0)
    hi_1 = translate_en_to_hi(en_1)
    hi_2 = translate_en_to_hi(en_2)
    hi_3 = translate_en_to_hi(en_3)
    hi_4 = translate_en_to_hi(en_4)

    ep_id = f"DAILY_{date_compact}_{slot_idx+1:02d}_{cat.replace(' ', '_').replace('&', 'AND')}"
    return {
        "id": ep_id,
        "date_label": date_str,
        "template": template,
        "hook_banner": clean_title[:36].upper(),
        "voice": story["voice"],
        "bgm": story["bgm"],
        "phrases": [
            {"hi": hi_0, "en": en_0[:120], "scene": 0},
            {"hi": hi_1, "en": en_1[:120], "scene": 1},
            {"hi": hi_2, "en": en_2[:120], "scene": 1},
            {"hi": hi_3, "en": en_3[:120], "scene": 2},
            {"hi": hi_4, "en": en_4[:120], "scene": 3},
            {"hi": "ऐसी ही पूरी जानकारी वाली खबरें और रोज एक फ्री एआई टूल हिंदी में पाने के लिए द फैक्ट इंजन को सब्सक्राइब करें!",
             "en": "Subscribe to The Fact Engine for full news & free AI tools!", "scene": 4}
        ],
        "scenes": build_news_scenes(slot_idx, cat, clean_title, sents, entities, nums, date_str)
    }

def build_ai_tool_episode(tool, date_str, date_compact):
    tname = tool["tool"]
    ep_id = f"DAILY_{date_compact}_03_FREE_AI_TOOL"
    return {
        "id": ep_id,
        "date_label": date_str,
        "template": "UNMACHINE_GOLD",
        "hook_banner": f"FREE AI TOOL: {tname[:22]}",
        "voice": "hi-IN-SwaraNeural",
        "bgm": "science",
        "phrases": [
            {"hi": tool["hi_hook"], "en": tool["en_hook"], "scene": 0},
            {"hi": f"चलिए स्टेप बाय स्टेप समझते हैं कि {tname} काम कैसे करता है और इसे फ्री में कैसे इस्तेमाल करें।",
             "en": f"Let's see step-by-step how {tname} works for free!", "scene": 1},
            {"hi": f"स्टेप वन: अपने ब्राउजर में {tool['where']} खोलें और अपने गूगल या फ्री अकाउंट से साइन इन करें।",
             "en": f"Step 1: Open {tool['where']} and sign in free.", "scene": 1},
            {"hi": tool["hi_body"], "en": tool["en_body"], "scene": 2},
            {"hi": "स्टूडेंट्स, डेवलपर्स, क्रिएटर्स और ऑफिस वर्क के लिए यह टूल हर महीने हजारों रुपये बचा सकता है।",
             "en": "Students, creators & devs can save thousands every month!", "scene": 3},
            {"hi": "ऐसे ही रोज एक नया फ्री एआई टूल और बड़ी खबरें डिटेल में पाने के लिए द फैक्ट इंजन को सब्सक्राइब करें!",
             "en": "Subscribe to The Fact Engine for daily free AI tools!", "scene": 4}
        ],
        "scenes": [
            {
                "type": "SPEC_TABLE", "pill": "FREE AI TOOL", "heading": "STOP PAYING NOW",
                "watermark": "01", "hero": tname[:22],
                "rows": [
                    {"k": "INSTEAD OF", "v": tool["replaces"][:24]},
                    {"k": "COST", "v": tool["cost"][:24]},
                    {"k": "WHERE", "v": tool["where"][:24]}
                ],
                "badge": tool["badge"][:22]
            },
            {
                "type": "TIMELINE", "pill": "STEP BY STEP", "heading": f"HOW TO USE {tname[:18]}",
                "steps": [
                    {"title": "STEP 1: OPEN LINK", "desc": tool["where"][:32], "color": [250, 204, 21]},
                    {"title": "STEP 2: FREE LOGIN", "desc": "Zero credit card needed", "color": [56, 189, 248]},
                    {"title": "STEP 3: RUN WORKFLOW", "desc": tool["badge"][:32], "color": [16, 185, 129]},
                ]
            },
            {
                "type": "GRID_2X2", "pill": "KEY FEATURES", "heading": f"WHY {tname[:18]}",
                "cards": [{"title": c[0], "sub": c[1]} for c in tool["cards"][:4]]
            },
            {
                "type": "WAVEFORM_STAT", "pill": "ZERO COST STACK", "heading": "2026 FREE AI PICK",
                "stat_badge": tool["cost"][:18], "bottom_text": tool["where"][:34]
            },
            {
                "type": "VERTICAL_BARS", "pill": "MONTHLY SAVINGS", "heading": "PAID VS FREE TOOL",
                "cols": [
                    {"label": "PAID AI", "val": "RS 1,999/MO", "ratio": 0.90, "color": [226, 232, 240]},
                    {"label": tname[:12], "val": "RS 0 FREE!", "ratio": 0.22, "color": [250, 204, 21]}
                ],
                "bottom_text": f"TRY FREE AT {tool['where'][:20]}"
            }
        ]
    }

def run_cycle(plan_only=False):
    now_ist = datetime.datetime.now()
    date_str = now_ist.strftime("%b %d, %Y").upper()
    date_compact = now_ist.strftime("%Y%m%d")
    log(f"Starting Smart Brain 3-video daily cycle (2 News + 1 Free AI Tool) for {date_str}")

    used_set = load_used()
    day_num = now_ist.timetuple().tm_yday

    # Brain picks 2 distinct high-impact news stories + 1 Free AI Tool
    story_1 = pick_best_news(NEWS_PILLAR_1_FEEDS, "WORLD NEWS", "Top Global Story Today", used_set)
    story_2 = pick_best_news(NEWS_PILLAR_2_FEEDS, "AI & TECH", "Top Tech & Economy Shift", used_set)
    ai_tool = pick_free_ai_tool(used_set, day_num)

    tpl_1 = ALL_TEMPLATES[(day_num * 3 + 0) % len(ALL_TEMPLATES)]
    tpl_2 = ALL_TEMPLATES[(day_num * 3 + 1) % len(ALL_TEMPLATES)]
    if tpl_1 == "UNMACHINE_GOLD":
        tpl_1 = ALL_TEMPLATES[(day_num * 3 + 2) % len(ALL_TEMPLATES)]

    ep1 = build_news_episode(0, story_1, tpl_1, date_str, date_compact)
    ep2 = build_news_episode(1, story_2, tpl_2, date_str, date_compact)
    ep3 = build_ai_tool_episode(ai_tool, date_str, date_compact)
    ep1["anim_mode"] = ANIM_MODES[(day_num * 3 + 0) % len(ANIM_MODES)]
    ep2["anim_mode"] = ANIM_MODES[(day_num * 3 + 1) % len(ANIM_MODES)]
    ep3["anim_mode"] = ANIM_MODES[(day_num * 3 + 2) % len(ANIM_MODES)]

    episodes = [
        (ep1, story_1["category"], story_1["title"], story_1["summary"]),
        (ep2, story_2["category"], story_2["title"], story_2["summary"]),
        (ep3, "FREE AI TOOLS", f"Free AI Tool: {ai_tool['tool']} ({ai_tool['cost']})", ai_tool["en_body"]),
    ]

    if plan_only:
        for idx, (ep, cat, title, _) in enumerate(episodes):
            log(f"[PLAN {idx+1}/3] {cat} | Template: {ep['template']} | Title: {title}")
        return

    yt_ready = os.path.exists(os.path.join(BASE_DIR, "client_secrets.json")) and os.path.exists(os.path.join(BASE_DIR, "youtube_token.json"))
    meta_ready = os.path.exists(os.path.join(BASE_DIR, "meta_config.json"))

    for idx, (spec, cat, title, summary) in enumerate(episodes):
        spec_path = os.path.join(META_DIR, f"daily_episode_{idx+1}.json")
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=2, ensure_ascii=False)

        log(f"[{idx+1}/3] Rendering {spec['id']} using template {spec['template']}...")
        res = subprocess.run(["python", os.path.join(BASE_DIR, "auto_news_engine.py"), "--spec", spec_path], capture_output=True, text=True)
        if res.returncode != 0:
            log(f"ERROR rendering slot {idx+1}: {res.stderr[-300:]}")
            continue

        mp4_path = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{spec['id']}.mp4")
        yt_title = f"{title[:72]} ({date_str}) #Shorts"
        yt_desc = f"{title}\n\n{summary}\n\nDate: {date_str}\nSubscribe to The Fact Engine for daily updates! #Shorts #TheFactEngine"

        if yt_ready and os.path.exists(mp4_path):
            offset_h = SLOT_OFFSETS_HOURS[idx]
            cmd = [
                "python", os.path.join(BASE_DIR, "youtube_uploader.py"),
                "--upload", mp4_path, "--title", yt_title, "--description", yt_desc,
                "--tags", f"{cat},Free AI Tools,World News,Hindi Facts,The Fact Engine,Shorts"
            ]
            if offset_h > 0:
                pub_utc = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=offset_h)).strftime("%Y-%m-%dT%H:%M:%SZ")
                cmd.extend(["--publish-at", pub_utc])
            else:
                cmd.extend(["--privacy", "public"])
            up = subprocess.run(cmd, capture_output=True, text=True)
            log(f"YouTube upload slot {idx+1}: {up.stdout.strip()} {up.stderr.strip()}")

        if meta_ready and os.path.exists(mp4_path):
            m_up = subprocess.run(["python", os.path.join(BASE_DIR, "meta_uploader.py"), "--upload", mp4_path, "--caption", yt_desc], capture_output=True, text=True)
            log(f"Meta (FB/IG) upload slot {idx+1}: {m_up.stdout.strip()} {m_up.stderr.strip()}")

    save_used(used_set)
    log("Smart Brain 3-video cycle finished!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-only", action="store_true", help="Preview today's 3 selected topics without rendering")
    args = parser.parse_args()
    run_cycle(plan_only=args.plan_only)
