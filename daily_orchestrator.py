import argparse
import datetime
import html
import json
import os
import re
import subprocess
import textwrap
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
    "VOLT_LIME", "OCEAN_DEPTH", "COPPER_TECH", "FROST_INDIGO", "CRIMSON_PULSE",
    "HEX_MESH", "DNA_HELIX", "SCANLINES", "ORBIT_SPARKS", "TRIANGLE_NET",
    "PULSE_GRID", "METEOR_STREAKS", "EQ_SPECTRUM", "DEEP_INDIGO"
]

FLOW_STYLES = ["TOP_BAR", "DUAL_BEAM", "CORNER_RIBBON", "PULSE_BORDER", "DOT_TRACKER"]

ANIM_MODES = [
    "SLIDE_LEFT", "ZOOM_IN", "SLIDE_UP", "SPLIT_WIPE", "DROP_BOUNCE",
    "PULSE_FLASH", "SLIDE_RIGHT", "SLIDE_DOWN", "ZOOM_OUT", "IRIS_CIRCLE",
    "CROSSFADE", "WIPE_LEFT", "WIPE_RIGHT", "WIPE_DOWN", "WIPE_UP",
    "DIAGONAL_WIPE", "BLINDS_HORIZ", "BLINDS_VERT", "ROTATE_ZOOM", "CARD_FLIP"
]

# 1) International Top-5 News RSS feeds
INTL_NEWS_FEEDS = [
    ("INTERNATIONAL", "http://feeds.bbci.co.uk/news/world/rss.xml"),
    ("INTERNATIONAL", "https://www.sciencedaily.com/rss/all.xml"),
    ("INTERNATIONAL", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("INTERNATIONAL", "https://news.google.com/rss/search?q=world+news+when:1d&hl=en-US&gl=US&ceid=US:en"),
]

# 2) India National Top-5 News RSS feeds (strictly India-focused)
INDIA_NATIONAL_FEEDS = [
    ("INDIA NEWS", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms"),
    ("INDIA NEWS", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("INDIA NEWS", "https://news.google.com/rss/headlines/section/geo/India?hl=en-IN&gl=IN&ceid=IN:en"),
]

INDIA_BIZ_TECH_FEEDS = [
    ("INDIA BIZ & TECH", "https://economictimes.indiatimes.com/rssfeedsdefault.cms"),
    ("INDIA BIZ & TECH", "https://news.google.com/rss/search?q=India+AI+OR+economy+OR+RBI+OR+startup+when:2d&hl=en-IN&gl=IN&ceid=IN:en"),
]

# 3) Live Free AI Tool Discovery feeds
FREE_AI_DISCOVERY_FEEDS = [
    "https://hnrss.org/newest?q=Show+HN+AI+free+OR+open-source",
    "https://www.producthunt.com/feed",
    "https://news.google.com/rss/search?q=%22free+AI+tool%22+OR+%22open-source+AI%22+launch+when:7d&hl=en-IN&gl=IN&ceid=IN:en",
]

VIRAL_KEYWORDS = {
    "ai": 5, "free": 5, "open-source": 5, "launch": 4, "breakthrough": 5,
    "google": 4, "openai": 4, "microsoft": 4, "apple": 4, "nvidia": 4,
    "india": 5, "delhi": 3, "mumbai": 3, "rbi": 4, "isro": 5, "modi": 3,
    "global": 3, "billion": 4, "trillion": 4, "record": 4, "ban": 4,
    "economy": 3, "market": 3, "space": 4, "chip": 4, "2026": 3,
}

FREE_AI_TOOLS_CATALOG = [
    {
        "tool": "GOOGLE AI STUDIO", "replaces": "CHATGPT PLUS RS 1999", "cost": "RS 0 FREE TIER",
        "where": "aistudio.google.com", "badge": "100% FREE IN BROWSER",
        "cards": [("GEMINI MODELS", "latest flagship AI"), ("LONG CONTEXT", "1M+ tokens free"), ("NO PAYWALL", "just Gmail login"), ("API READY", "build apps free")],
        "hi_hook": "आज भी लाखों लोग हर महीने दो हजार रुपये देकर एआई चैट यूज कर रहे हैं, जबकि गूगल एआई स्टूडियो बिल्कुल फ्री है!",
        "en_hook": "Millions pay Rs 2,000/mo, while Google AI Studio is 100% free!",
        "hi_body": "गूगल एआई स्टूडियो में आप लेटेस्ट जेमिनी मॉडल्स, कोडिंग और पीडीएफ एनालिसिस सीधे ब्राउजर में फ्री चला सकते हैं।",
        "en_body": "Run latest Gemini models, coding, and PDF analysis free in browser!",
    },
    {
        "tool": "NOTEBOOK LM", "replaces": "PAID RESEARCH APPS", "cost": "RS 0 WITH GMAIL",
        "where": "notebooklm.google", "badge": "50 PDFS -> 1 PODCAST",
        "cards": [("50 SOURCES", "PDFs, docs & links"), ("AUDIO OVERVIEW", "instant AI podcast"), ("CITATIONS", "exact page source"), ("STUDY FAST", "notes & quizzes")],
        "hi_hook": "पचास भारी पीडीएफ पढ़ने में हफ्ते लगते हैं, लेकिन गूगल का नोटबुक एलएम उन्हें मिनटों में पॉडकास्ट बना देता है!",
        "en_hook": "Google NotebookLM turns 50 PDFs into an audio podcast in minutes!",
        "hi_body": "अपने नोट्स, रिसर्च पेपर या यूट्यूब लिंक अपलोड करें और सटीक समरी और ऑडियो एक्सप्लेनर मुफ्त पाएं।",
        "en_body": "Upload PDFs or links for instant summaries and audio explainers at Rs 0!",
    },
    {
        "tool": "GROQ CLOUD", "replaces": "SLOW PAID APIS", "cost": "RS 0 FAST TIER",
        "where": "console.groq.com", "badge": "500+ TOKENS / SEC",
        "cards": [("ULTRA FAST", "instant AI replies"), ("LLAMA & WHISPER", "top open models"), ("FREE API KEY", "build bots fast"), ("VOICE TO TEXT", "Whisper large free")],
        "hi_hook": "अगर आपको पलक झपकते ही जवाब देने वाला एआई और फ्री एपीआई चाहिए, तो ग्रोक क्लाउड गेम चेंजर है!",
        "en_hook": "Need instant AI speed and a free API? Groq Cloud is a game changer!",
        "hi_body": "यहां लामा और व्हिस्पर जैसे ओपन-सोर्स मॉडल्स बिजली की रफ्तार से चलते हैं और फ्री टियर भी मिलता है।",
        "en_body": "Run Llama and Whisper at lightning speed with a free developer tier!",
    },
    {
        "tool": "OLLAMA LOCAL AI", "replaces": "CLOUD SUBSCRIPTIONS", "cost": "RS 0 OFFLINE AI",
        "where": "ollama.com", "badge": "100% PRIVATE OFFLINE",
        "cards": [("NO INTERNET", "runs on your PC"), ("ZERO FEES", "unlimited prompts"), ("FULL PRIVACY", "data stays local"), ("ONE COMMAND", "easy install")],
        "hi_hook": "क्या आप बिना इंटरनेट और बिना एक रुपया दिए अपने लैपटॉप पर खुद का चैटजीपीटी चलाना चाहते हैं?",
        "en_hook": "Want to run AI locally on your laptop with zero internet and Rs 0?",
        "hi_body": "ओलामा की मदद से आप डीपसीक, क्वेन और लामा जैसे मॉडल्स एक कमांड में ऑफलाइन चला सकते हैं।",
        "en_body": "Ollama runs DeepSeek, Qwen, and Llama offline on your PC in 1 command!",
    },
    {
        "tool": "PERPLEXITY FREE", "replaces": "SLOW SEARCHING", "cost": "RS 0 DAILY SEARCH",
        "where": "perplexity.ai", "badge": "REAL-TIME CITATIONS",
        "cards": [("LIVE WEB", "2026 real-time data"), ("SOURCE LINKS", "verified citations"), ("RESEARCH MODE", "deep topic answers"), ("NO ADS", "clean fast UI")],
        "hi_hook": "दस वेबसाइट खोलकर रिसर्च करने का समय गया, परप्लेक्सिटी एआई कुछ ही सेकंड में पक्के सोर्स के साथ जवाब देता है!",
        "en_hook": "Skip 10 browser tabs — Perplexity gives cited answers in seconds!",
        "hi_body": "स्टूडेंट्स, क्रिएटर्स और न्यूज रिसर्च के लिए यह फ्री में लाइव वेब डेटा और डायरेक्ट लिंक दिखाता है।",
        "en_body": "Live web search with verified source links, completely free!",
    },
    {
        "tool": "HUGGING FACE", "replaces": "PAID AI PLAYGROUNDS", "cost": "RS 0 OPEN HUB",
        "where": "huggingface.co/spaces", "badge": "1000S OF FREE APPS",
        "cards": [("FREE SPACES", "try any AI live"), ("IMAGE & AUDIO", "open-source tools"), ("ZERO SETUP", "runs in browser"), ("COMMUNITY", "newest AI daily")],
        "hi_hook": "दुनिया का सबसे बड़ा फ्री एआई मार्केटप्लेस जहां हर दिन नए इमेज, ऑडियो और कोडिंग टूल्स मुफ्त टेस्ट कर सकते हैं!",
        "en_hook": "Test thousands of new image, audio, and coding AI tools free!",
        "hi_body": "हगिंग फेस स्पेसेस पर बिना किसी सब्सक्रिप्शन के हजारों ओपन-सोर्स एआई डेमो सीधे ब्राउजर में चलते हैं।",
        "en_body": "Hugging Face Spaces runs thousands of open-source AI demos in browser!",
    },
    {
        "tool": "GITHUB COPILOT FREE", "replaces": "PAID CODE EDITORS", "cost": "RS 0 FOR DEVS",
        "where": "github.com/copilot", "badge": "FREE IN VS CODE",
        "cards": [("AUTO COMPLETE", "smart code lines"), ("CHAT IN IDE", "fix bugs fast"), ("MULTI MODEL", "top AI models"), ("FREE TIER", "monthly quota free")],
        "hi_hook": "कोडिंग सीखने वालों और डेवलपर्स के लिए गिटहब कोपायलट अब वीएस कोड में बिल्कुल फ्री टियर के साथ आता है!",
        "en_hook": "GitHub Copilot now has a free tier directly inside VS Code!",
        "hi_body": "अब बिना क्रेडिट कार्ड के आप रियल-टाइम कोड सजेशन और बग फिक्सिंग का फायदा उठा सकते हैं।",
        "en_body": "Get AI code completion and bug fixes free without a credit card!",
    },
    {
        "tool": "GOOGLE COLAB", "replaces": "EXPENSIVE GPUS", "cost": "RS 0 CLOUD GPU",
        "where": "colab.research.google", "badge": "FREE T4 GPU",
        "cards": [("FREE GPU", "train ML models"), ("PYTHON READY", "zero install"), ("DRIVE SYNC", "save notebooks"), ("STUDENT BEST", "learn AI free")],
        "hi_hook": "महंगा जीपीयू लैपटॉप खरीदने की जरूरत नहीं, गूगल कोलाब आपको ब्राउजर में फ्री क्लाउड जीपीयू देता है!",
        "en_hook": "No expensive GPU needed — Google Colab gives free cloud GPUs!",
        "hi_body": "पायथन और मशीन लर्निंग के प्रोजेक्ट्स बिना सेटअप के सीधे अपने गूगल अकाउंट से मुफ्त चलाएं।",
        "en_body": "Run Python and ML notebooks in the cloud with free GPU access!",
    },
]

# 4 videos/day posted immediately: 1 International Top-5 + 2 National (India) Top-5 + 1 Free AI Tool
SLOT_OFFSETS_HOURS = [0.0, 0.0, 0.0, 0.0]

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
        json.dump(sorted(list(used_set))[-1200:], f, indent=2)

def fetch_candidates(rss_url, category):
    items = []
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        nodes = root.findall(".//item")
        if not nodes:
            nodes = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        def first_el(parent, tags):
            for tg in tags:
                el = parent.find(tg)
                if el is not None:
                    return el
            return None
        for item in nodes[:15]:
            t_el = first_el(item, ("title", "{http://www.w3.org/2005/Atom}title"))
            d_el = first_el(item, ("description", "{http://www.w3.org/2005/Atom}content", "{http://www.w3.org/2005/Atom}summary"))
            l_el = first_el(item, ("link", "{http://www.w3.org/2005/Atom}link"))
            title = html.unescape((t_el.text or "")).strip() if t_el is not None else ""
            title = re.sub(r"\s+-\s+[^-]{2,35}$", "", title).strip()
            desc = html.unescape(re.sub(r"<[^>]+>", "", (d_el.text or "")).strip()) if d_el is not None else ""
            desc = re.sub(r"\s*Discussion\s*\|\s*Link\s*$", "", re.sub(r"\s+", " ", desc)).strip()[:320]
            link = ""
            if l_el is not None:
                link = (l_el.text or l_el.attrib.get("href", "")).strip()
            if title and not title.endswith("..."):
                items.append({"category": category, "title": title, "summary": desc, "link": link})
    except Exception as e:
        log(f"RSS fetch warning ({rss_url}): {e}")
    return items

def smart_trim_sentence(text, max_len=140):
    t = re.sub(r"\s+", " ", (text or "")).strip()
    if len(t) <= max_len:
        return t
    sub = t[:max_len]
    # Prefer ending at a full sentence
    m = re.search(r"^(.{35,}[.!?])\s", sub + " ")
    if m:
        return m.group(1).strip()
    # Otherwise cut at last whole word and drop dangling connector words
    words = sub.rsplit(" ", 1)[0].split()
    dangling = {"a", "an", "the", "to", "of", "in", "for", "and", "or", "with", "as", "by", "on", "at", "from", "that", "which"}
    while len(words) > 4 and words[-1].lower().strip(",;:-") in dangling:
        words.pop()
    return " ".join(words).rstrip(",;:-")

def translate_en_to_hi(text):
    clean = re.sub(r"[\"'()\[\]]+", "", re.sub(r"\s+", " ", text or "")).strip()
    if not clean:
        return ""
    try:
        q = urllib.parse.quote(clean[:280])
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
    if title in used_set:
        return -999
    tl = title.lower()
    score = sum(pts for kw, pts in VIRAL_KEYWORDS.items() if kw in tl)
    if 28 <= len(title) <= 95:
        score += 4
    if len(item["summary"]) >= 60:
        score += 2
    if len(title) > 135:
        score -= 8
    return score

def is_similar_story(t1, t2):
    stop = {"the", "and", "for", "with", "that", "this", "from", "into", "over", "after", "says", "said", "amid", "near", "what", "how", "why", "will", "new", "india", "world", "news"}
    w1 = {w for w in re.findall(r"[a-z0-9]{3,}", t1.lower()) if w not in stop}
    w2 = {w for w in re.findall(r"[a-z0-9]{3,}", t2.lower()) if w not in stop}
    if not w1 or not w2:
        return False
    overlap = len(w1 & w2)
    return overlap >= 3 or (overlap / min(len(w1), len(w2))) >= 0.45

def pick_top_5_news(feeds, fallback_cat, used_set, chosen_today=None):
    if chosen_today is None:
        chosen_today = []
    pool = []
    for cat, rss in feeds:
        pool.extend(fetch_candidates(rss, cat))
    unique = []
    for p in pool:
        if p["title"] in used_set:
            continue
        if any(is_similar_story(p["title"], prev["title"]) for prev in unique + chosen_today):
            continue
        unique.append(p)
    unique.sort(key=lambda x: score_story(x, used_set), reverse=True)
    chosen = []
    for cand in unique:
        if not any(is_similar_story(cand["title"], c["title"]) for c in chosen + chosen_today):
            chosen.append(cand)
            used_set.add(cand["title"])
        if len(chosen) >= 5:
            break
    while len(chosen) < 5:
        n = len(chosen) + 1
        chosen.append({
            "category": fallback_cat,
            "title": f"{fallback_cat} Major Highlight #{n}",
            "summary": "Key policy, technology and market update.",
            "link": "",
        })
    return chosen

def pick_live_free_ai_tool(used_set, day_num):
    # First try live discovery from Product Hunt / HN Show HN / Google News AI Launches
    live_pool = []
    for rss in FREE_AI_DISCOVERY_FEEDS:
        for item in fetch_candidates(rss, "FREE AI"):
            tl = item["title"].lower()
            desc_l = (item["summary"] or "").lower()
            if desc_l.startswith("article url") or desc_l.startswith("comments url") or len(item["summary"] or "") < 28:
                continue
            if any(k in tl for k in ("ai", "llm", "gpt", "agent", "model", "open", "free", "tool", "code", "voice")):
                raw_name = re.split(r"[:\-–|]", item["title"])[0].replace("Show HN", "").strip()
                clean_name = "".join(ch for ch in raw_name if ord(ch) < 128).strip()[:24].upper()
                if len(clean_name) >= 4 and len(clean_name.split()) <= 4 and not clean_name.startswith(("WITH ", "HOW ", "WHY ", "WHAT ")) and f"TOOL::{clean_name}" not in used_set:
                    live_pool.append((clean_name, item))
    if live_pool:
        tname, item = live_pool[0]
        used_set.add(f"TOOL::{tname}")
        used_set.add(item["title"])
        domain = "producthunt.com"
        m = re.search(r"https?://([^/]+)", item.get("link", ""))
        if m:
            domain = m.group(1).replace("www.", "")[:24]
        desc_en = smart_trim_sentence(item["summary"] or item["title"], 220)
        if not desc_en.endswith((".", "!", "?")):
            desc_en += "."
        hi_desc = translate_en_to_hi(desc_en)
        hi_tname = translate_en_to_hi(tname.lower())
        return {
            "tool": tname,
            "replaces": "PAID AI TOOLS",
            "cost": "FREE / OPEN-SOURCE",
            "where": domain,
            "badge": "NEW MARKET LAUNCH",
            "cards": [("LIVE LAUNCH", "trending in market"), ("FREE ACCESS", "no heavy paywall"), ("AI POWERED", "saves hours daily"), ("SOURCE", domain[:18])],
            "hi_hook": f"मार्केट में एक नया फ्री एआई टूल, {hi_tname}, तेजी से वायरल हो रहा है, आइए जानते हैं यह क्या करता है!",
            "en_hook": f"New free AI tool {tname} is trending in the market!",
            "hi_body": hi_desc,
            "en_body": smart_trim_sentence(desc_en, 115),
        }

    # Fallback to curated catalog (never repeating until exhausted)
    for tool in FREE_AI_TOOLS_CATALOG:
        key = f"TOOL::{tool['tool']}"
        if key not in used_set:
            used_set.add(key)
            return tool
    return FREE_AI_TOOLS_CATALOG[day_num % len(FREE_AI_TOOLS_CATALOG)]

def build_top5_news_episode(slot_idx, ep_tag, cat_label, stories, template, anim_mode, date_str, date_compact):
    ep_id = f"DAILY_{date_compact}_{slot_idx+1:02d}_{ep_tag}"
    phrases = []
    scenes = []

    for i, st in enumerate(stories[:5]):
        full_t = smart_trim_sentence("".join(ch for ch in st["title"] if ord(ch) < 128).strip(), 160)
        if not full_t.endswith((".", "!", "?")):
            full_t += "."
        clean_t = smart_trim_sentence(full_t, 68)
        short_h = smart_trim_sentence(full_t, 28).upper()
        wrapped_28 = textwrap.wrap(clean_t, width=28) or [short_h]
        w_l1 = wrapped_28[0]
        w_l2 = wrapped_28[1] if len(wrapped_28) > 1 else date_str
        wrapped_32 = textwrap.wrap(clean_t, width=32) or [short_h]
        w32_1 = wrapped_32[0]
        w32_2 = wrapped_32[1] if len(wrapped_32) > 1 else date_str
        hi_t = translate_en_to_hi(full_t)
        if not hi_t.endswith(("।", ".", "!", "?")):
            hi_t += "।"
        if i == 0:
            prefix_hi = f"आज {translate_en_to_hi(date_str)} की पांच बड़ी खबरें। पहली बड़ी खबर, "
        elif i == 4:
            prefix_hi = "पांचवीं और आखिरी बड़ी खबर, "
        else:
            prefix_hi = f"नंबर {i+1}, "
        outro_hi = " इनमें से कौन-सी खबर सबसे बढ़िया लगी, 1 से 5 में कमेंट करें, और द फैक्ट इंजन को सब्सक्राइब करें!" if i == 4 else ""
        phrases.append({
            "hi": f"{prefix_hi}{hi_t}{outro_hi}",
            "en": f"#{i+1}: {smart_trim_sentence(full_t, 105)}",
            "scene": i,
        })

        # Alternate crisp visual types across the 5 news items (clean word-wrapped lines)
        if i == 0:
            if slot_idx % 2 == 0:
                scenes.append({
                    "type": "ALERT_BREAKING", "pill": f"{cat_label} #1", "heading": short_h,
                    "line1": w_l1, "line2": f"TOP 5 {cat_label} • {date_str[:6]}",
                })
            else:
                scenes.append({
                    "type": "SPEC_TABLE", "pill": f"{cat_label} #1", "heading": short_h,
                    "watermark": "01", "hero": "TOP STORY #1",
                    "rows": [{"k": "CATEGORY", "v": cat_label[:22]}, {"k": "HEADLINE", "v": w_l1[:24]}, {"k": "DATE", "v": date_str}],
                    "badge": "BREAKING 2026",
                })
        elif i == 1:
            scenes.append({
                "type": "QUOTE_CARD" if slot_idx != 1 else "KEY_WORD_HIGHLIGHT",
                "pill": f"{cat_label} #2", "heading": "NEWS #2",
                "top_line": "STORY #2", "highlight": w_l1[:22].upper(), "sub": w_l2,
                "line1": w_l1, "line2": w_l2, "source": f"{cat_label} • #2",
            })
        elif i == 2:
            scenes.append({
                "type": "NUMBER_SPOTLIGHT" if slot_idx == 2 else "HEADLINE_CARD",
                "pill": f"{cat_label} #3", "heading": "NEWS #3",
                "big": "#3", "line1": w_l1, "line2": w_l2,
                "center_stat": "#3", "sub_line_1": w32_1, "sub_line_2": w32_2,
            })
        elif i == 3:
            scenes.append({
                "type": "STEP_CARDS", "pill": f"{cat_label} #4", "heading": "TOP STORIES UPDATE",
                "items": [
                    {"title": "NEWS #4", "desc": w32_1},
                    {"title": "KEY DETAIL", "desc": w32_2},
                    {"title": "DATE", "desc": date_str},
                ],
            })
        else:
            scenes.append({
                "type": "CTA_SUMMARY" if slot_idx % 2 == 0 else "WAVEFORM_STAT",
                "pill": f"{cat_label} #5", "heading": "NEWS #5 & WRAP-UP",
                "line1": w_l1, "line2": "COMMENT 1 TO 5 BELOW",
                "stat_badge": "5 / 5 DONE", "bottom_text": w32_1,
            })

    return {
        "id": ep_id,
        "date_label": date_str,
        "template": template,
        "anim_mode": anim_mode,
        "kinetic_captions": True,
        "hook_banner": f"TOP 5 {cat_label[:22]} ({date_str[:6]})",
        "voice": "hi-IN-SwaraNeural",
        "bgm": "editorial" if slot_idx < 2 else "psychology",
        "phrases": phrases,
        "scenes": scenes,
    }

def build_ai_tool_episode(tool, anim_mode, date_str, date_compact):
    tname = tool["tool"]
    ep_id = f"DAILY_{date_compact}_04_FREE_AI_TOOL"
    ai_tpl = "DEEP_INDIGO" if (datetime.datetime.now().timetuple().tm_yday % 2 == 0) else "UNMACHINE_GOLD"
    return {
        "id": ep_id,
        "date_label": date_str,
        "template": ai_tpl,
        "anim_mode": anim_mode,
        "kinetic_captions": True,
        "hook_banner": f"FREE AI TOOL - {tname[:22]}",
        "voice": "hi-IN-SwaraNeural",
        "bgm": "science",
        "phrases": [
            {"hi": tool["hi_hook"], "en": tool["en_hook"], "scene": 0},
            {"hi": f"चलिए स्टेप बाय स्टेप समझते हैं कि {tname} काम कैसे करता है और इसे फ्री में कैसे चलाएं।",
             "en": f"Step-by-step: how {tname} works for free!", "scene": 1},
            {"hi": f"स्टेप वन: {tool['where']} खोलें और बिना किसी पेड प्लान के शुरू करें।",
             "en": f"Step 1: Open {tool['where']} free.", "scene": 1},
            {"hi": tool["hi_body"], "en": tool["en_body"], "scene": 2},
            {"hi": "स्टूडेंट्स, डेवलपर्स और क्रिएटर्स के लिए यह टूल हर महीने हजारों रुपये बचा सकता है।",
             "en": "Saves students, creators & devs thousands monthly!", "scene": 3},
            {"hi": "इस टूल का डायरेक्ट लिंक पाने के लिए कमेंट में AI लिखें, और रोज नए फ्री एआई टूल्स के लिए द फैक्ट इंजन को सब्सक्राइब करें!",
             "en": "Comment 'AI' for the link & subscribe to The Fact Engine!", "scene": 4},
        ],
        "scenes": [
            {
                "type": "SPEC_TABLE", "pill": "FREE AI TOOL", "heading": "STOP PAYING NOW",
                "watermark": "01", "hero": tname[:22],
                "rows": [
                    {"k": "INSTEAD OF", "v": tool["replaces"][:24]},
                    {"k": "COST", "v": tool["cost"][:24]},
                    {"k": "WHERE", "v": tool["where"][:24]},
                ],
                "badge": tool["badge"][:22],
            },
            {
                "type": "UI_APP_WINDOW", "pill": "LIVE WORKSPACE", "heading": f"OPEN {tname[:18]}",
                "url": tool["where"][:32], "app_title": tname[:22],
                "prompt_txt": f"Try {tname[:18]} free in browser...",
                "out_txt": tool["badge"][:34],
                "pills": ["IN BROWSER", "RS 0 FREE", "NO CARD"],
            },
            {
                "type": "UI_SPLIT_CARDS", "pill": "KEY FEATURES", "heading": f"WHY {tname[:18]}",
                "left_head": "FEATURES",
                "left_rows": [c[0][:18] for c in tool["cards"][:4]],
                "right_head": "ACCESS",
                "right_rows": ["FREE TIER", "RS 0 COST", "FAST SETUP", "2026 READY"],
            },
            {
                "type": "WAVEFORM_STAT", "pill": "ZERO COST STACK", "heading": "2026 FREE AI PICK",
                "stat_badge": tool["cost"][:18], "bottom_text": tool["where"][:34],
            },
            {
                "type": "VERTICAL_BARS", "pill": "MONTHLY SAVINGS", "heading": "PAID VS FREE TOOL",
                "cols": [
                    {"label": "PAID AI", "val": "RS 1,999/MO", "ratio": 0.90, "color": [226, 232, 240]},
                    {"label": tname[:12], "val": "RS 0 FREE!", "ratio": 0.22, "color": [250, 204, 21]},
                ],
                "bottom_text": f"TRY FREE AT {tool['where'][:20]}",
            },
        ],
    }

def run_cycle(plan_only=False):
    now_ist = datetime.datetime.now()
    date_str = now_ist.strftime("%b %d, %Y").upper()
    date_compact = now_ist.strftime("%Y%m%d")
    log(f"Starting 4-video cycle (1 Intl Top-5 + 2 India National Top-5 + 1 Free AI Tool) for {date_str}")

    used_set = load_used()
    day_num = now_ist.timetuple().tm_yday

    intl_5 = pick_top_5_news(INTL_NEWS_FEEDS, "INTERNATIONAL", used_set)
    nat_5_a = pick_top_5_news(INDIA_NATIONAL_FEEDS, "INDIA NEWS", used_set, intl_5)
    nat_5_b = pick_top_5_news(INDIA_BIZ_TECH_FEEDS, "INDIA BIZ & TECH", used_set, intl_5 + nat_5_a)
    ai_tool = pick_live_free_ai_tool(used_set, day_num)

    tpls = [ALL_TEMPLATES[(day_num * 4 + i) % len(ALL_TEMPLATES)] for i in range(3)]
    tpls = [t if t != "UNMACHINE_GOLD" else ALL_TEMPLATES[(day_num + 5) % len(ALL_TEMPLATES)] for t in tpls]
    anims = [ANIM_MODES[(day_num * 4 + i) % len(ANIM_MODES)] for i in range(4)]

    ep1 = build_top5_news_episode(0, "INTL_TOP5", "WORLD NEWS", intl_5, tpls[0], anims[0], date_str, date_compact)
    ep2 = build_top5_news_episode(1, "INDIA_TOP5_1", "INDIA NEWS", nat_5_a, tpls[1], anims[1], date_str, date_compact)
    ep3 = build_top5_news_episode(2, "INDIA_TOP5_2", "INDIA BIZ & TECH", nat_5_b, tpls[2], anims[2], date_str, date_compact)
    ep4 = build_ai_tool_episode(ai_tool, anims[3], date_str, date_compact)
    for fi, epx in enumerate((ep1, ep2, ep3, ep4)):
        epx["flow_style"] = FLOW_STYLES[(day_num + fi) % len(FLOW_STYLES)]

    episodes = [
        (ep1, "INTERNATIONAL", f"Top 5 World News Today ({date_str})", " | ".join(s["title"][:45] for s in intl_5)),
        (ep2, "INDIA NEWS", f"Top 5 India National News Today ({date_str})", " | ".join(s["title"][:45] for s in nat_5_a)),
        (ep3, "INDIA BIZ & TECH", f"Top 5 India Business & Tech News ({date_str})", " | ".join(s["title"][:45] for s in nat_5_b)),
        (ep4, "FREE AI TOOLS", f"Free AI Tool: {ai_tool['tool']} ({ai_tool['cost']})", ai_tool["en_body"]),
    ]

    if plan_only:
        for idx, (ep, cat, title, summary) in enumerate(episodes):
            log(f"[PLAN {idx+1}/4] {cat} | Template: {ep['template']} | Anim: {ep['anim_mode']} | {title}")
            log(f"   Items: {summary}")
        return

    yt_ready = os.path.exists(os.path.join(BASE_DIR, "client_secrets.json")) and os.path.exists(os.path.join(BASE_DIR, "youtube_token.json"))
    meta_ready = os.path.exists(os.path.join(BASE_DIR, "meta_config.json"))

    for idx, (spec, cat, title, summary) in enumerate(episodes):
        spec_path = os.path.join(META_DIR, f"daily_episode_{idx+1}.json")
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=2, ensure_ascii=False)

        log(f"[{idx+1}/4] Rendering {spec['id']} ({spec['template']} / {spec['anim_mode']})...")
        res = subprocess.run(["python", os.path.join(BASE_DIR, "auto_news_engine.py"), "--spec", spec_path], capture_output=True, text=True)
        if res.returncode != 0:
            log(f"ERROR rendering slot {idx+1}: {res.stderr[-300:]}")
            continue

        mp4_path = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{spec['id']}.mp4")
        yt_title = f"{title[:72]} #Shorts"
        yt_desc = f"{title}\n\n{summary}\n\nDate: {date_str}\nSubscribe to The Fact Engine for daily updates! #Shorts #TheFactEngine"

        if yt_ready and os.path.exists(mp4_path):
            cmd = [
                "python", os.path.join(BASE_DIR, "youtube_uploader.py"),
                "--upload", mp4_path, "--title", yt_title, "--description", yt_desc,
                "--tags", f"{cat},Top 5 News,India News,World News,Free AI Tools,The Fact Engine,Shorts",
                "--privacy", "public",
            ]
            up = subprocess.run(cmd, capture_output=True, text=True)
            log(f"YouTube upload slot {idx+1}: {up.stdout.strip()} {up.stderr.strip()}")

        if meta_ready and os.path.exists(mp4_path):
            m_up = subprocess.run(["python", os.path.join(BASE_DIR, "meta_uploader.py"), "--upload", mp4_path, "--caption", yt_desc], capture_output=True, text=True)
            log(f"Meta (FB/IG) upload slot {idx+1}: {m_up.stdout.strip()} {m_up.stderr.strip()}")

    save_used(used_set)
    log("4-video Top-5 News + Live Free AI Tool cycle finished!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-only", action="store_true", help="Preview today's 4 selected videos without rendering")
    args = parser.parse_args()
    run_cycle(plan_only=args.plan_only)
