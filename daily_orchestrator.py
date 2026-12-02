import datetime
import json
import os
import re
import subprocess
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

# 5 daily pillars; template rotates across all 15 templates day-by-day!
FEEDS = [
    ("WORLD NEWS", "http://feeds.bbci.co.uk/news/world/rss.xml", "hi-IN-MadhurNeural", "editorial"),
    ("AI & TECH",  "https://www.wired.com/feed/tag/ai/latest/rss", "hi-IN-SwaraNeural", "science"),
    ("SCIENCE",    "https://www.sciencedaily.com/rss/all.xml", "hi-IN-MadhurNeural", "science"),
    ("ECONOMY",    "http://feeds.bbci.co.uk/news/business/rss.xml", "hi-IN-SwaraNeural", "psychology"),
    ("TECH & CS",  "https://feeds.arstechnica.com/arstechnica/technology-lab", "hi-IN-MadhurNeural", "editorial"),
]

SLOT_OFFSETS_HOURS = [0.0, 0.0, 0.0, 0.0, 0.0]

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
        json.dump(sorted(list(used_set))[-500:], f, indent=2)

def fetch_fresh_headline(rss_url, fallback_title, used_set):
    try:
        req = urllib.request.Request(rss_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            if not title or title in used_set:
                continue
            desc = re.sub(r"<[^>]+>", "", (item.findtext("description") or "")).strip()
            used_set.add(title)
            return title, desc[:220]
    except Exception as e:
        log(f"RSS fetch warning ({rss_url}): {e}")
    return fallback_title, "Major global update shaping technology, science, and everyday life."

def build_varied_scenes(slot_idx, category, clean_title, date_str):
    # Rotate distinct scene sequences & chart types so every video looks unique!
    s_head = {
        "type": "HEADLINE_CARD", "pill": f"{category} UPDATE",
        "heading": clean_title[:34].upper(), "center_stat": f"#{slot_idx+1}",
        "sub_line_1": clean_title[:34].upper(), "sub_line_2": f"DAILY BRIEFING • {date_str}"
    }
    s_time = {
        "type": "TIMELINE", "pill": "WHAT CHANGED", "heading": "3 KEY POINTS",
        "steps": [
            {"title": "1. THE BREAKTHROUGH", "desc": clean_title[:34].upper(), "color": [56, 189, 248]},
            {"title": "2. WHY IT MATTERS", "desc": "DIRECT GLOBAL IMPACT", "color": [16, 185, 129]},
            {"title": "3. WHAT COMES NEXT", "desc": "FAST ADOPTION IN 2026", "color": [250, 204, 21]}
        ]
    }
    s_bar = {
        "type": "BAR_CHART", "pill": "IMPACT METER", "heading": "ATTENTION & GROWTH",
        "bars": [
            {"label": "PAST PACE", "value_text": "1X", "ratio": 0.25, "color": [239, 68, 68]},
            {"label": "NEW SHIFT", "value_text": "HIGH IMPACT", "ratio": 0.88, "color": [16, 185, 129]}
        ]
    }
    s_donut = {
        "type": "DONUT_STAT", "pill": "GLOBAL RELEVANCE", "heading": "INDUSTRY SHIFT SCORE",
        "percent": 82 + (slot_idx * 3), "sub_label": f"{category} IMPACT",
        "bottom_text": f"TRENDING WORLDWIDE • {date_str}"
    }
    s_curve = {
        "type": "LINE_CURVE", "pill": "GROWTH CURVE", "heading": "ADOPTION TRAJECTORY",
        "bottom_text": "RAPID SHIFT IN 2026"
    }
    s_comp = {
        "type": "COMPARISON", "pill": "THE FACT ENGINE", "heading": "BEFORE VS NOW",
        "left": {"title": "BEFORE", "points": ["SLOWER PACE", "LIMITED REACH", "OLD SYSTEM"]},
        "right": {"title": "NOW", "points": ["GLOBAL SHIFT", "FAST IMPACT", date_str]}
    }
    s_spec = {
        "type": "SPEC_TABLE", "pill": f"{category} BRIEF", "heading": "KEY BREAKDOWN",
        "watermark": f"0{slot_idx+1}", "hero": short[:22],
        "rows": [
            {"k": "CATEGORY", "v": category},
            {"k": "IMPACT", "v": "HIGH GLOBAL SHIFT"},
            {"k": "DATE", "v": date_str}
        ],
        "badge": "VERIFIED 2026"
    }
    s_grid = {
        "type": "GRID_2X2", "pill": "4 CORE PILLARS", "heading": "WHAT CHANGES NOW",
        "cards": [
            {"title": "SPEED", "sub": "faster execution"},
            {"title": "SCALE", "sub": "global adoption"},
            {"title": "COST", "sub": "lower barrier"},
            {"title": "FUTURE", "sub": date_str}
        ]
    }
    s_wave = {
        "type": "WAVEFORM_STAT", "pill": "AUDIO SUMMARY", "heading": f"{category} SIGNAL",
        "stat_badge": "TOP TRENDING", "bottom_text": short[:34]
    }

    layouts = [
        [s_spec, s_grid, s_bar, s_wave],
        [s_head, s_wave, s_spec, s_curve],
        [s_grid, s_donut, s_spec, s_time],
        [s_spec, s_comp, s_wave, s_bar],
        [s_head, s_grid, s_wave, s_comp],
    ]
    return layouts[slot_idx % len(layouts)]

def build_episode_spec(slot_idx, category, title, summary, template, voice, bgm, date_str, date_compact):
    clean_title = "".join(ch for ch in title if ord(ch) < 128).strip()[:64] or f"Top {category} Update"
    short_banner = clean_title[:36].upper()
    ep_id = f"DAILY_{date_compact}_{slot_idx+1:02d}_{category.replace(' ', '_').replace('&', 'AND')}"

    return {
        "id": ep_id,
        "date_label": date_str,
        "template": template,
        "hook_banner": short_banner,
        "voice": voice,
        "bgm": bgm,
        "phrases": [
            {"hi": f"आज {date_str} की बड़ी {category} खबर: {clean_title}!",
             "en": f"Today {date_str} {category} update: {clean_title}!", "scene": 0},
            {"hi": "दुनिया भर के एक्सपर्ट्स इस बड़े बदलाव पर नजर रखे हुए हैं क्योंकि इसका असर सीधे आम लोगों और टेक्नोलॉजी पर पड़ेगा।",
             "en": "Experts worldwide are watching this major shift impacting people and technology.", "scene": 1},
            {"hi": f"मुख्य बात यह है: {summary[:140] if summary else clean_title}।",
             "en": f"Key takeaway: {summary[:110] if summary else clean_title}.", "scene": 2},
            {"hi": "ऐसी ही रोजाना काम की खबरें हिंदी में समझने के लिए द फैक्ट इंजन को सब्सक्राइब जरूर करें!",
             "en": "Subscribe to The Fact Engine for daily world updates in simple Hindi!", "scene": 3}
        ],
        "scenes": build_varied_scenes(slot_idx, category, clean_title, date_str)
    }

def run_cycle():
    now_ist = datetime.datetime.now()
    date_str = now_ist.strftime("%b %d, %Y").upper()
    date_compact = now_ist.strftime("%Y%m%d")
    log(f"Starting 5-video varied-template daily cycle for {date_str} (5 PM -> 5 PM)")

    used_set = load_used()
    yt_ready = os.path.exists(os.path.join(BASE_DIR, "client_secrets.json")) and os.path.exists(os.path.join(BASE_DIR, "youtube_token.json"))
    meta_ready = os.path.exists(os.path.join(BASE_DIR, "meta_config.json"))

    day_num = now_ist.timetuple().tm_yday
    for idx, (cat, rss, voice, bgm) in enumerate(FEEDS):
        tpl = ALL_TEMPLATES[(day_num * 5 + idx) % len(ALL_TEMPLATES)]
        title, summary = fetch_fresh_headline(rss, f"Top {cat} Story", used_set)
        spec = build_episode_spec(idx, cat, title, summary, tpl, voice, bgm, date_str, date_compact)
        spec_path = os.path.join(META_DIR, f"daily_episode_{idx+1}.json")
        with open(spec_path, "w", encoding="utf-8") as f:
            json.dump(spec, f, indent=2, ensure_ascii=False)

        log(f"[{idx+1}/5] Rendering {spec['id']} using template {tpl}...")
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
                "--tags", f"{cat},World News,Hindi Facts,The Fact Engine,Shorts"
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
    log("Daily 5-video cycle finished!")

if __name__ == "__main__":
    run_cycle()
