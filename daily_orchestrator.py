import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

from analytics_tracker import record_published_metadata
from content_brain import (
    apply_pronunciation_dictionary,
    are_stories_thematically_related,
    build_numerical_manifest,
    is_incomplete_text,
    verbalize_hindi_text,
    load_content_history,
    make_caption_chunks,
    rewrite_complete_headline,
    sanitize_tts_hindi,
    save_content_history,
    select_focused_stories,
    select_verified_ai_tool,
    smart_trim,
    spec_content_hash,
    strip_tracking_params,
    translate_en_to_hi,
    validate_and_repair_episode_spec,
)
from content_brain import build_news_presenter_script
from llm_client import export_llm_consumption_report, get_llm_usage_stats, run_llm_preflight, set_llm_stage_context
from quality_gate import evaluate_video_quality
from schedule_manager import (
    SLOT_STATE_PATH,
    VALID_SLOT_IDS,
    acquire_slot_reservation,
    load_schedule,
    resolve_slot_publish_policy,
    sync_and_push_durable_state,
    update_slot_reservation,
)

IST_TZ = ZoneInfo("Asia/Kolkata")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
LOG_FILE = os.path.join(META_DIR, "daily_run.log")
HISTORY_FILE = os.path.join(META_DIR, "used_headlines.json")
UPLOAD_STATE_FILE = os.path.join(META_DIR, "upload_state.json")
SLOT_CHECKPOINT_FILE = os.path.join(META_DIR, "slot_checkpoints.json")
VALIDATION_RULES_VERSION = "v2.3.4_s1"
CLAIM_VERIFICATION_FILE = os.path.join(BASE_DIR, "claim_verification.json")
QUALITY_REPORTS_FILE = os.path.join(BASE_DIR, "quality_reports.json")
ACOUSTIC_VALIDATION_FILE = os.path.join(BASE_DIR, "acoustic_validation.json")
LLM_PREFLIGHT_FILE = os.path.join(BASE_DIR, "LLM_PROVIDER_PREFLIGHT.json")
CATEGORY_PLANNING_FILE = os.path.join(BASE_DIR, "CATEGORY_PLANNING_REPORT.json")
os.makedirs(META_DIR, exist_ok=True)

# 4 Consistent Signature Brand Identities + YouTube Category IDs
SIGNATURE_IDENTITIES = {
    "INTL_TOP5": ("SIG_INTL_NAVY", "SLIDE_LEFT", "editorial", "25"),
    "INDIA_TOP5_1": ("SIG_INDIA_SAFFRON", "CROSSFADE", "editorial", "25"),
    "INDIA_TOP5_2": ("SIG_BIZ_EMERALD", "ZOOM_IN", "psychology", "28"),
    "FREE_AI_TOOL": ("SIG_AI_INDIGO", "CROSSFADE", "science", "27"),
}

INTL_NEWS_FEEDS = [
    ("INTERNATIONAL", "http://feeds.bbci.co.uk/news/world/rss.xml"),
    ("INTERNATIONAL", "https://www.sciencedaily.com/rss/all.xml"),
    ("INTERNATIONAL", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
]

INDIA_NATIONAL_FEEDS = [
    ("INDIA NEWS", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms"),
    ("INDIA NEWS", "https://www.thehindu.com/news/national/feeder/default.rss"),
    ("INDIA NEWS", "https://news.google.com/rss/headlines/section/geo/India?hl=en-IN&gl=IN&ceid=IN:en"),
]

INDIA_BIZ_TECH_FEEDS = [
    ("INDIA BIZ & TECH", "https://economictimes.indiatimes.com/rssfeedsdefault.cms"),
    ("INDIA BIZ & TECH", "https://www.livemint.com/rss/economy"),
    ("INDIA BIZ & TECH", "https://www.livemint.com/rss/technology"),
    ("INDIA BIZ & TECH", "https://www.thehindu.com/business/feeder/default.rss"),
    ("INDIA BIZ & TECH", "https://www.thehindubusinessline.com/economy/feeder/default.rss"),
    ("INDIA BIZ & TECH", "https://inc42.com/feed/"),
]

INDIA_BIZ_ALT_FEEDS = [
    ("INDIA BIZ & TECH", "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("INDIA BIZ & TECH", "https://www.sciencedaily.com/rss/computers_math/artificial_intelligence.xml"),
]


def log(msg):
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_json_file(path, default_val):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_val


def save_json_file(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def build_clean_yt_title(raw_headline, is_short=True):
    """Build complete, word-boundary YouTube title (45-75 chars) with zero mid-word slicing."""
    clean = rewrite_complete_headline(raw_headline, "", max_len=66)
    if is_incomplete_text(clean):
        clean = raw_headline.strip().rstrip(",;:-")
    suffix = " #Shorts" if is_short and "#shorts" not in clean.lower() else ""
    out = f"{clean}{suffix}"
    if len(out) > 95:
        out = f"{clean[:85].rsplit(' ', 1)[0].rstrip(',;:-')}{suffix}"
    return out


def build_clean_yt_description(spec, cat, date_str):
    """Build clean description without duplicating title or printing 500-char Google redirect URLs."""
    summary_hi = (spec["phrases"][0]["hi"] if spec.get("phrases") else "").strip()
    src_lines = []
    for cv in spec.get("claim_verifications", [])[:4]:
        pub = cv.get("original_publisher") or cat
        canon = strip_tracking_params(cv.get("canonical_url") or "")
        if canon and "news.google.com" not in canon:
            src_lines.append(f"- {pub}: {canon}")
        else:
            src_lines.append(f"- {pub} (verified {date_str})")
    src_block = "\n".join(dict.fromkeys(src_lines)) or f"- {cat} ({date_str})"
    cat_tag = cat.replace(" ", "").replace("&", "")
    return (
        f"{summary_hi}\n\n"
        f"Verified Sources ({date_str}):\n{src_block}\n\n"
        f"Note: Original procedural animations with AI-assisted Hindi narration.\n"
        f"#Shorts #TheFactEngine #HindiNews #{cat_tag}\n"
        f"[TFE_ID:{spec['id']}]"
    )


def build_verified_ai_episode(tool, date_str, date_compact):
    tpl, anim, bgm, cat_id = SIGNATURE_IDENTITIES["FREE_AI_TOOL"]
    ep_id = f"DAILY_{date_compact}_04_FREE_AI_TOOL"
    tname = tool["tool"]
    free_status = "100% OPEN-SOURCE" if tool.get("open_source") else "FREE TIER AVAILABLE"
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    claim_records = [{
        "claim": f"{tname}: {tool['free_plan']} ({tool['free_limits']})",
        "original_publisher": tool["domain"],
        "canonical_url": tool["official_url"],
        "source_url": tool["official_url"],
        "source_type": "primary_official",
        "pub_timestamp": "",
        "last_verified_at": tool["verified_date"],
        "retrieval_timestamp": now_iso,
        "verified_at": now_iso,
        "supporting_evidence": f"Official docs check ({tool.get('doc_evidence', 'verified')}); account: {tool['account_req']}",
        "extraction_method": "official_url_check",
        "relevance_score": 0.95,
        "entailment": "SUPPORTS",
        "numerical_consistency": "MATCHED",
        "confidence": 0.95,
        "status": "VERIFIED" if tool.get("http_verified") else "PARTIALLY_SUPPORTED",
        "free_plan_verified": bool(tool.get("http_verified")),
        "numerical_values": [],
    }]
    yt_title = build_clean_yt_title(f"{tname}: Free AI Tool Breakdown & Limits")
    return {
        "id": ep_id,
        "yt_title": yt_title,
        "yt_category_id": cat_id,
        "default_audio_language": "hi",
        "editorial_version": "v2.3",
        "ai_tool_id": tool.get("id", tname.lower().replace(" ", "_")),
        "date_label": date_str,
        "template": tpl,
        "anim_mode": anim,
        "flow_style": "TOP_BAR",
        "kinetic_captions": True,
        "hide_hook_banner": True,
        "show_mascot": True,
        "hook_banner": f"FREE AI TOOL - {tname}",
        "voice": "hi-IN-SwaraNeural",
        "bgm": bgm,
        "source_urls": [tool["official_url"]],
        "claim_verifications": claim_records,
        "numerical_manifest": build_numerical_manifest([
            {"hi": apply_pronunciation_dictionary(tool["hi_hook"])},
            {"hi": apply_pronunciation_dictionary(tool["hi_demo"])},
            {"hi": apply_pronunciation_dictionary(f"फ्री प्लान में शामिल है, {tool['free_limits']}।")},
        ], claim_records),
        "story_titles_raw": [tname],
        "phrases": [
            {"hi": apply_pronunciation_dictionary(tool["hi_hook"]), "tts_hi": sanitize_tts_hindi(verbalize_hindi_text(apply_pronunciation_dictionary(tool["hi_hook"]))), "en": tool["en_hook"], "en_segments": make_caption_chunks(tool["en_hook"]), "scene": 0},
            {"hi": apply_pronunciation_dictionary(tool["hi_demo"]), "tts_hi": sanitize_tts_hindi(verbalize_hindi_text(apply_pronunciation_dictionary(tool["hi_demo"]))), "en": tool["en_demo"], "en_segments": make_caption_chunks(tool["en_demo"]), "scene": 1},
            {
                "hi": apply_pronunciation_dictionary(
                    tool.get("hi_limits")
                    or (
                        "फ्री प्लान में लोकल उपयोग पूरी तरह मुफ्त है, बस आपके सिस्टम की रैम और जीपीयू क्षमता पर निर्भर करता है। लोकल सीएलआई के लिए अकाउंट की जरूरत नहीं होती।"
                        if tool.get("open_source")
                        else f"मुफ्त योजना में {translate_en_to_hi(tool['free_limits'])} की सुविधा मिलती है और इसके लिए {translate_en_to_hi(tool['account_req'])} बनाना होता है।"
                    )
                ),
                "tts_hi": sanitize_tts_hindi(verbalize_hindi_text(apply_pronunciation_dictionary(
                    tool.get("hi_limits")
                    or (
                        "फ्री प्लान में लोकल उपयोग पूरी तरह मुफ्त है, बस आपके सिस्टम की रैम और जी पी यू क्षमता पर निर्भर करता है। लोकल सी एल आई के लिए अकाउंट की जरूरत नहीं होती।"
                        if tool.get("open_source")
                        else f"मुफ्त योजना में {translate_en_to_hi(tool['free_limits'])} की सुविधा मिलती है और इसके लिए {translate_en_to_hi(tool['account_req'])} बनाना होता है।"
                    )
                ))),
                "en": f"Free limits: {tool['free_limits']}",
                "en_segments": make_caption_chunks(f"Free limits: {tool['free_limits']}"),
                "scene": 2,
            },
            {
                "hi": apply_pronunciation_dictionary("क्या आप इस एआई टूल को अपने वर्कफ़्लो में आज़माएंगे?"),
                "tts_hi": sanitize_tts_hindi(apply_pronunciation_dictionary("क्या आप इस एआई टूल को अपने वर्कफ़्लो में आज़माएंगे?")),
                "en": "Will you try this free AI tool in your workflow?",
                "en_segments": make_caption_chunks("Will you try this free AI tool in your workflow?"),
                "scene": 3,
            },
        ],
        "scenes": [
            {
                "type": "SPEC_TABLE", "pill": free_status, "heading": tname,
                "watermark": "01", "hero": tname,
                "rows": [
                    {"k": "FREE PLAN", "v": "YES (WITH LIMITS)" if not tool.get("open_source") else "100% FREE / OSS"},
                    {"k": "ACCOUNT", "v": smart_trim(tool["account_req"], 26)},
                    {"k": "OFFICIAL URL", "v": tool["domain"]},
                ],
                "badge": f"VERIFIED {date_str}",
            },
            {
                "type": "UI_APP_WINDOW", "pill": "CONCEPTUAL DEMO", "heading": f"HOW {tname} WORKS",
                "url": tool["domain"], "app_title": tname,
                "prompt_txt": smart_trim(tool["purpose"], 38),
                "out_txt": smart_trim(tool["free_plan"], 38),
                "pills": [smart_trim(free_status, 16), smart_trim(tool["domain"], 18), "CHECK DOCS"],
            },
            {
                "type": "UI_SPLIT_CARDS", "pill": "VERIFIED LIMITS", "heading": "FREE PLAN DETAILS",
                "left_head": "FEATURES",
                "left_rows": tool["features"][:4],
                "right_head": "VERIFICATION",
                "right_rows": [
                    "OPEN SOURCE" if tool.get("open_source") else "FREEMIUM TIER",
                    tool["domain"],
                    date_str,
                    "OFFICIAL DOCS",
                ],
            },
            {
                "type": "CTA_SUMMARY", "pill": "YOUR VIEW", "heading": tname,
                "line1": "WILL YOU USE THIS TOOL?",
                "line2": f"OFFICIAL: {tool['domain']}",
            },
        ],
    }


def build_episode_bundle(slot_idx, key, cat_label, stories, date_str, date_compact):
    tpl, anim, bgm, cat_id = SIGNATURE_IDENTITIES[key]
    phrases, scenes, source_urls, claim_verifications, hook_candidates = build_news_presenter_script(stories, key, cat_label, date_str)
    ep_id = f"DAILY_{date_compact}_{slot_idx + 1:02d}_{key}"
    yt_title = build_clean_yt_title(stories[0].get("_rewritten") or stories[0]["title"])
    return {
        "id": ep_id,
        "yt_title": yt_title,
        "yt_category_id": cat_id,
        "default_audio_language": "hi",
        "editorial_version": "v2.3",
        "date_label": date_str,
        "template": tpl,
        "anim_mode": anim,
        "flow_style": "TOP_BAR",
        "kinetic_captions": True,
        "hide_hook_banner": True,
        "show_mascot": False,
        "hook_banner": f"{cat_label} ({date_str[:6]})",
        "voice": "hi-IN-SwaraNeural",
        "bgm": bgm,
        "source_urls": source_urls,
        "claim_verifications": claim_verifications,
        "numerical_manifest": build_numerical_manifest(phrases, claim_verifications),
        "thematic_relationship_verified": (len(stories) <= 1) or are_stories_thematically_related(stories[0], stories[1]),
        "hook_candidates": hook_candidates,
        "story_titles_raw": [s.get("_rewritten") or s["title"] for s in stories],
        "phrases": phrases,
        "scenes": scenes,
    }


def resolve_publish_schedule(publish_time_ist="17:00", now_ist=None):
    """Resolve absolute Asia/Kolkata target publish time (e.g. 17:00 IST -> 11:30 UTC) with late-publication policy."""
    if not publish_time_ist or ":" not in str(publish_time_ist):
        return {"mode": "immediate", "publish_at_utc": None, "target_ist": None, "late_delay_sec": 0.0}
    hh, mm = [int(x) for x in str(publish_time_ist).strip().split(":")[:2]]
    cur_ist = now_ist or datetime.datetime.now(IST_TZ)
    if cur_ist.tzinfo is None:
        cur_ist = cur_ist.replace(tzinfo=IST_TZ)
    target_ist = cur_ist.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if cur_ist >= target_ist - datetime.timedelta(minutes=2):
        delay_sec = round(max(0.0, (cur_ist - target_ist).total_seconds()), 1)
        return {"mode": "late_immediate", "publish_at_utc": None, "target_ist": target_ist.isoformat(), "late_delay_sec": delay_sec}
    target_utc = target_ist.astimezone(datetime.timezone.utc)
    return {"mode": "scheduled", "publish_at_utc": target_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "target_ist": target_ist.isoformat(), "late_delay_sec": 0.0}


def persist_durable_state(upload_state, used_set, content_history=None):
    """Save state locally and push immediately on GitHub Actions to survive runner termination."""
    save_json_file(UPLOAD_STATE_FILE, upload_state)
    save_json_file(HISTORY_FILE, sorted(list(used_set))[-1500:])
    if content_history is not None:
        save_content_history(content_history)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        branch = os.environ.get("GITHUB_REF_NAME", "main")
        sync_and_push_durable_state(BASE_DIR, META_DIR, branch)


def run_cycle(dry_run=False, plan_only=False, publish_offset_hours=0.0, publish_time_ist="17:00", strict_eval=False, resume_slots=False, slot_filter=None, execution_mode="full_batch", slot_id=None, schedule_version=None, target_date=None):
    now_ist = datetime.datetime.now(IST_TZ)
    if target_date:
        td = datetime.date.fromisoformat(str(target_date))
        now_ist = now_ist.replace(year=td.year, month=td.month, day=td.day)
    date_str = now_ist.strftime("%b %d, %Y").upper()
    date_compact = now_ist.strftime("%Y%m%d")
    require_mandatory = (not dry_run) or bool(strict_eval)
    dev_resume = bool(dry_run and resume_slots)
    if execution_mode not in ("full_batch", "single_slot"):
        raise ValueError(f"Invalid execution_mode: {execution_mode}")

    schedule_cfg = None
    exec_id = None
    if execution_mode == "single_slot" or schedule_version:
        schedule_cfg = load_schedule(expected_version=schedule_version)
    if execution_mode == "single_slot":
        if slot_id not in VALID_SLOT_IDS:
            raise ValueError(f"Invalid slot_id for single_slot mode: {slot_id!r}. Valid: {VALID_SLOT_IDS}")
        if schedule_cfg.get("paused"):
            log(f"SCHEDULE_PAUSED: Emergency pause active in {schedule_cfg.get('schedule_version')}; skipping {slot_id}.")
            return
        ok_res, res_msg, exec_id = acquire_slot_reservation(date_compact, slot_id, dry_run=dry_run)
        if not ok_res:
            log(f"IDEMPOTENT_SKIP {date_compact}_{slot_id}: {res_msg}")
            return
        if not dry_run and os.environ.get("GITHUB_ACTIONS") == "true":
            won_lock = sync_and_push_durable_state(
                BASE_DIR, META_DIR, os.environ.get("GITHUB_REF_NAME", "main"),
                exclusive_key=f"{date_compact}_{slot_id}", expected_exec_id=exec_id,
            )
            if not won_lock:
                log(f"LOST_EXCLUSIVE_RESERVATION {date_compact}_{slot_id} ({exec_id}): another runner holds active lock. Aborting.")
                return
        slot_meta = next((s for s in schedule_cfg["slots"] if s["slot_id"] == slot_id), None)
        if not publish_time_ist or publish_time_ist == "17:00":
            if slot_meta:
                publish_time_ist = slot_meta["publish_time_ist"]

    set_llm_stage_context(slot_id or "global", "preflight")
    log(f"Starting V2.3.4.1 Pipeline (mode={execution_mode}, slot_id={slot_id}, exec_id={exec_id}, dry_run={dry_run}, strict_eval={strict_eval}, plan_only={plan_only}, resume_slots={dev_resume}, publish_time_ist={publish_time_ist}) for {date_str}")

    if not plan_only and require_mandatory:
        preflight = run_llm_preflight(output_path=LLM_PREFLIGHT_FILE)
        log(f"LLM Preflight: available={preflight['available']} provider={preflight.get('provider')} model={preflight.get('model')} error={preflight.get('error_category')}")
        if not preflight["available"]:
            log("FAIL_CLOSED: Mandatory LLM preflight failed before rendering. Aborting pipeline.")
            sys.exit(1)

    used_set = set(load_json_file(HISTORY_FILE, []))
    upload_state = load_json_file(UPLOAD_STATE_FILE, {})
    content_history = load_content_history()
    day_num = now_ist.timetuple().tm_yday

    want_intl = (execution_mode == "full_batch") or (slot_id == "INTL_TOP5")
    want_nat = (execution_mode == "full_batch") or (slot_id == "INDIA_TOP5_1")
    want_biz = (execution_mode == "full_batch") or (slot_id == "INDIA_TOP5_2")
    want_ai = (execution_mode == "full_batch") or (slot_id == "FREE_AI_TOOL")

    # Cross-slot same-day headline deduplication from durable content_history
    same_day_selected = [
        {"title": st.get("normalized_headline", ""), "link": st.get("canonical_url", "")}
        for st in (content_history.get("stories") or [])
        if str(st.get("pub_date", "")).startswith(now_ist.strftime("%Y-%m-%d")) and st.get("normalized_headline")
    ]

    intl_stats, nat_stats, biz_stats = {}, {}, {}
    intl_stories = select_focused_stories(INTL_NEWS_FEEDS, "WORLD NEWS", used_set, same_day_selected, count=1, history_data=content_history, planning_stats=intl_stats) if want_intl else []
    nat_stories = select_focused_stories(INDIA_NATIONAL_FEEDS, "INDIA NEWS", used_set, same_day_selected + intl_stories, count=1, history_data=content_history, planning_stats=nat_stats) if want_nat else []
    biz_stories = select_focused_stories(INDIA_BIZ_TECH_FEEDS, "BIZ & TECH", used_set, same_day_selected + intl_stories + nat_stories, count=1, history_data=content_history, planning_stats=biz_stats) if want_biz else []
    if want_biz and not biz_stories:
        alt_stats = {}
        biz_stories = select_focused_stories(INDIA_BIZ_ALT_FEEDS, "BIZ & TECH", used_set, same_day_selected + intl_stories + nat_stories, count=1, history_data=content_history, planning_stats=alt_stats)
        if alt_stats:
            biz_stats["alternative_search"] = alt_stats
            biz_stats["verified_count"] = alt_stats.get("verified_count", 0)
            biz_stats["selected_stories"] = alt_stats.get("selected_stories", [])

    ai_tool = select_verified_ai_tool(used_set, day_num, history_data=content_history, cooldown_days=30) if want_ai else None

    planning_report = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "expected_categories": [slot_id] if execution_mode == "single_slot" else ["INTL_TOP5", "INDIA_TOP5_1", "INDIA_TOP5_2", "FREE_AI_TOOL"],
        "categories": {
            "INTL_TOP5": {**intl_stats, "expected_category": "INTL_TOP5", "status": "PLANNED" if intl_stories else "FAILED_NO_VERIFIED_STORIES"},
            "INDIA_TOP5_1": {**nat_stats, "expected_category": "INDIA_TOP5_1", "status": "PLANNED" if nat_stories else "FAILED_NO_VERIFIED_STORIES"},
            "INDIA_TOP5_2": {**biz_stats, "expected_category": "INDIA_TOP5_2", "status": "PLANNED" if biz_stories else "FAILED_NO_VERIFIED_STORIES"},
            "FREE_AI_TOOL": {
                "expected_category": "FREE_AI_TOOL",
                "candidate_count": 1 if ai_tool else 0,
                "verified_count": 1 if ai_tool else 0,
                "rejected_count": 0 if ai_tool else 1,
                "rejection_reasons": {} if ai_tool else {"no_verified_ai_tool": 1},
                "selected_stories": [ai_tool.get("name") or ai_tool.get("tool") or ai_tool.get("id", "")] if ai_tool else [],
                "status": "PLANNED" if ai_tool else "FAILED_NO_VERIFIED_TOOL",
            },
        },
        "all_four_planned": bool(intl_stories or nat_stories or biz_stories or ai_tool) if execution_mode == "single_slot" else bool(intl_stories and nat_stories and biz_stories and ai_tool),
    }
    save_json_file(CATEGORY_PLANNING_FILE, planning_report)
    if not planning_report["all_four_planned"]:
        missing = [k for k, v in planning_report["categories"].items() if v["status"] != "PLANNED"]
        log(f"PLAN_MISSING_CATEGORY: Missing {missing}. See CATEGORY_PLANNING_REPORT.json.")

    jobs = []
    if intl_stories:
        ep1 = build_episode_bundle(0, "INTL_TOP5", "WORLD NEWS", intl_stories, date_str, date_compact)
        jobs.append((ep1, "INTERNATIONAL", ep1["yt_title"], intl_stories))
    if nat_stories:
        ep2 = build_episode_bundle(1, "INDIA_TOP5_1", "INDIA NEWS", nat_stories, date_str, date_compact)
        jobs.append((ep2, "INDIA NEWS", ep2["yt_title"], nat_stories))
    if biz_stories:
        ep3 = build_episode_bundle(2, "INDIA_TOP5_2", "BIZ & TECH", biz_stories, date_str, date_compact)
        jobs.append((ep3, "BIZ & TECH", ep3["yt_title"], biz_stories))
    if ai_tool:
        ep4 = build_verified_ai_episode(ai_tool, date_str, date_compact)
        jobs.append((ep4, "FREE AI TOOLS", ep4["yt_title"], [ai_tool]))

    if plan_only:
        for idx, (spec, cat, title, _) in enumerate(jobs):
            log(f"[PLAN {idx + 1}/{len(jobs)}] {cat} | {spec['template']} | {title} | Sources: {len(spec['source_urls'])}")
        return

    yt_ready = os.path.exists(os.path.join(BASE_DIR, "client_secrets.json")) and os.path.exists(os.path.join(BASE_DIR, "youtube_token.json"))
    quality_reports = []
    any_failure = (len(jobs) < 1) if execution_mode == "single_slot" else (len(jobs) < 4)
    slot_ckpts = load_json_file(SLOT_CHECKPOINT_FILE, {}) if dry_run else {}
    filter_tokens = [s.strip().upper() for s in str(slot_filter or "").split(",") if s.strip()]

    for idx, (spec, cat, yt_title, raw_items) in enumerate(jobs):
        ep_id = spec["id"]
        if filter_tokens and str(idx + 1) not in filter_tokens and not any(t in ep_id.upper() for t in filter_tokens):
            log(f"Skipping {ep_id} due to --slot-filter={slot_filter}.")
            continue
        if not dry_run and upload_state.get(ep_id, {}).get("status") == "UPLOADED":
            log(f"Skipping {ep_id} — already uploaded ({upload_state[ep_id].get('video_id')}).")
            continue

        spec_path = os.path.join(META_DIR, f"v2_episode_{idx + 1}.json")
        mp4_path = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{ep_id}.mp4")
        srt_path = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{ep_id}.srt")

        if validate_and_repair_episode_spec(spec):
            log(f"PRE_RENDER_REPAIR applied on {ep_id} before rendering.")

        init_hash = spec_content_hash(spec)
        if dev_resume:
            ck = slot_ckpts.get(ep_id) or {}
            if (
                ck.get("passed") is True
                and ck.get("rules_version") == VALIDATION_RULES_VERSION
                and ck.get("spec_hash") == init_hash
                and os.path.exists(mp4_path)
                and os.path.exists(srt_path)
                and isinstance(ck.get("report"), dict)
            ):
                log(f"SLOT_CHECKPOINT_HIT {ep_id}: reusing verified dev checkpoint (score {ck['report'].get('score')}/100).")
                quality_reports.append(ck["report"])
                continue

        set_llm_stage_context(ep_id, "render_eval")

        report = None
        seen_hashes = set()
        for attempt in range(1, 4):
            cur_hash = spec_content_hash(spec)
            if cur_hash in seen_hashes:
                log(f"ABORT_IDENTICAL_RETRY {ep_id}: Regenerated content hash matches previous failed attempt; stopping retries.")
                break
            seen_hashes.add(cur_hash)
            save_json_file(spec_path, spec)
            log(f"[{idx + 1}/{len(jobs)}] Attempt {attempt}/3 rendering {ep_id} ({spec['template']} / {spec['anim_mode']})...")
            res = subprocess.run([sys.executable, os.path.join(BASE_DIR, "auto_news_engine.py"), "--spec", spec_path], capture_output=True, text=True)
            if res.returncode != 0:
                log(f"Render error on {ep_id}: {res.stderr[-300:]}")
                continue
            report = evaluate_video_quality(spec, mp4_path, srt_path, threshold=85, upload_state=None if dry_run else upload_state, require_mandatory_eval=require_mandatory)
            log(f"Quality Gate {ep_id}: passed={report['passed']} score={report['score']}/100 fails={report['critical_failures']}")
            if report["passed"]:
                break
            if attempt < 3:
                if validate_and_repair_episode_spec(spec, report=report):
                    log(f"POST_GATE_REPAIR applied on {ep_id} for attempt {attempt + 1}.")

        final_rep = report or {"id": ep_id, "passed": False, "score": 0, "critical_failures": ["Render failed"]}
        quality_reports.append(final_rep)
        if dry_run:
            slot_ckpts[ep_id] = {
                "id": ep_id,
                "rules_version": VALIDATION_RULES_VERSION,
                "spec_hash": init_hash,
                "passed": bool(final_rep.get("passed")),
                "score": final_rep.get("score", 0),
                "updated_at": datetime.datetime.now().isoformat(),
                "report": final_rep,
            }
            save_json_file(SLOT_CHECKPOINT_FILE, slot_ckpts)
        if not report or not report["passed"]:
            log(f"BLOCKED {ep_id}: Failed Quality Gate after 3 attempts. Skipping upload.")
            any_failure = True
            continue

        if dry_run:
            if execution_mode == "single_slot":
                sched_preview = resolve_slot_publish_policy(
                    slot_id, schedule_cfg,
                    publish_time_ist_override=publish_time_ist,
                    now_ist=now_ist, target_date_ist=now_ist.date(),
                )
                log(f"DRY_RUN_SCHEDULED_METADATA {ep_id}: mode={sched_preview['mode']} publish_at_utc={sched_preview['publish_at_utc']} target_ist={sched_preview['target_ist']}")
            log(f"DRY_RUN verified {ep_id}: {mp4_path} (score {report['score']}/100)")
            continue

        yt_desc = build_clean_yt_description(spec, cat, date_str)
        if yt_ready:
            rec = subprocess.run([sys.executable, os.path.join(BASE_DIR, "youtube_uploader.py"), "--reconcile-id", ep_id], capture_output=True, text=True)
            if rec.returncode == 0 and "RECONCILED_EXISTING:" in rec.stdout:
                vid_url = rec.stdout.split("RECONCILED_EXISTING:")[-1].strip().split()[0]
                vid_id = vid_url.rstrip("/").split("/")[-1]
                log(f"RECONCILED {ep_id} already on YouTube ({vid_id}). Skipping duplicate upload.")
                upload_state[ep_id] = {"status": "UPLOADED", "video_id": vid_id, "url": vid_url, "date": date_str, "reconciled": True}
                persist_durable_state(upload_state, used_set, content_history)
                if execution_mode == "single_slot":
                    update_slot_reservation(date_compact, slot_id, exec_id, "UPLOADED", detail=vid_id, dry_run=dry_run)
                continue
            if rec.returncode != 0 or "RECONCILE_ERROR:" in rec.stdout or "RECONCILE_ERROR:" in rec.stderr or "RECONCILED_NONE" not in rec.stdout:
                log(f"FAIL_CLOSED {ep_id}: Pre-upload reconciliation failed or ambiguous (rc={rec.returncode}): {rec.stdout.strip()} {rec.stderr.strip()}")
                any_failure = True
                continue

            if execution_mode == "single_slot":
                sched = resolve_slot_publish_policy(
                    slot_id, schedule_cfg,
                    publish_time_ist_override=publish_time_ist,
                    now_ist=now_ist, target_date_ist=now_ist.date(),
                )
                if sched["mode"] == "SKIPPED_MISSED_WINDOW":
                    log(f"SKIPPED_MISSED_WINDOW {ep_id}: {sched['skip_reason']}")
                    update_slot_reservation(date_compact, slot_id, exec_id, "SKIPPED_MISSED_WINDOW", detail=sched["skip_reason"], dry_run=dry_run)
                    continue
            else:
                fb_cfg = schedule_cfg or load_schedule()
                fb_slot = spec.get("slot")
                if fb_slot in VALID_SLOT_IDS and (not publish_time_ist or publish_time_ist == "17:00"):
                    sched = resolve_slot_publish_policy(
                        fb_slot, fb_cfg, now_ist=now_ist, target_date_ist=now_ist.date(),
                    )
                    if sched["mode"] == "SKIPPED_MISSED_WINDOW":
                        log(f"SKIPPED_MISSED_WINDOW {ep_id} (full_batch): {sched['skip_reason']}")
                        continue
                else:
                    sched = resolve_publish_schedule(publish_time_ist=publish_time_ist)
            cmd = [
                sys.executable, os.path.join(BASE_DIR, "youtube_uploader.py"),
                "--upload", mp4_path, "--title", yt_title, "--description", yt_desc,
                "--tags", f"{cat},The Fact Engine,Hindi News,Shorts",
                "--category", spec.get("yt_category_id", "28"),
                "--audio-lang", "hi", "--default-lang", "en", "--srt", srt_path,
            ]
            if sched["publish_at_utc"]:
                cmd.extend(["--publish-at", sched["publish_at_utc"]])
            else:
                if sched["mode"] == "late_immediate":
                    log(f"LATE_PUBLICATION {ep_id}: past target {sched['target_ist']} by {sched['late_delay_sec']}s; publishing immediately.")
                cmd.extend(["--privacy", "public"])

            up = subprocess.run(cmd, capture_output=True, text=True)
            log(f"YouTube upload {ep_id}: {up.stdout.strip()} {up.stderr.strip()}")
            if up.returncode == 0 and "UPLOAD_SUCCESS:" in up.stdout:
                vid_url = up.stdout.split("UPLOAD_SUCCESS:")[-1].strip().split()[0]
                vid_id = vid_url.rstrip("/").split("/")[-1]
                upload_state[ep_id] = {
                    "status": "UPLOADED", "video_id": vid_id, "url": vid_url, "date": date_str,
                    "publish_mode": sched["mode"], "publish_at_utc": sched["publish_at_utc"], "late_delay_sec": sched["late_delay_sec"],
                }
                now_utc_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
                if spec.get("ai_tool_id"):
                    content_history.setdefault("ai_tools", {})[spec["ai_tool_id"]] = now_utc_iso
                for st_obj in raw_items:
                    if isinstance(st_obj, dict) and "title" in st_obj:
                        content_history.setdefault("stories", []).append({
                            "story_id": st_obj.get("fingerprint"),
                            "canonical_url": strip_tracking_params(st_obj.get("link", "")),
                            "normalized_headline": st_obj.get("_rewritten") or st_obj["title"],
                            "semantic_fingerprint": st_obj.get("fingerprint"),
                            "category": cat,
                            "pub_date": now_utc_iso,
                            "video_id": vid_id,
                            "gen_status": "PASSED",
                            "upload_status": "UPLOADED",
                        })
                persist_durable_state(upload_state, used_set, content_history)
                if execution_mode == "single_slot":
                    update_slot_reservation(date_compact, slot_id, exec_id, "UPLOADED", detail=vid_id, dry_run=dry_run)
                hook_type = "question_curiosity" if "?" in spec["phrases"][0]["en"] else "fact_lead"
                record_published_metadata(
                    vid_id, cat, spec["template"], spec["anim_mode"], report["technical"]["duration"],
                    spec["phrases"][0]["hi"][:60], spec["phrases"][-1]["hi"][:60],
                    hook_type=hook_type, story_count=len(raw_items), editorial_version="v2.3",
                )
            else:
                post_rec = subprocess.run([sys.executable, os.path.join(BASE_DIR, "youtube_uploader.py"), "--reconcile-id", ep_id], capture_output=True, text=True)
                if post_rec.returncode == 0 and "RECONCILED_EXISTING:" in post_rec.stdout:
                    vid_url = post_rec.stdout.split("RECONCILED_EXISTING:")[-1].strip().split()[0]
                    vid_id = vid_url.rstrip("/").split("/")[-1]
                    log(f"POST_UPLOAD_RECONCILED {ep_id}: Upload landed on YouTube ({vid_id}) despite non-zero exit.")
                    upload_state[ep_id] = {"status": "UPLOADED", "video_id": vid_id, "url": vid_url, "date": date_str, "reconciled": True}
                    persist_durable_state(upload_state, used_set, content_history)
                    if execution_mode == "single_slot":
                        update_slot_reservation(date_compact, slot_id, exec_id, "UPLOADED", detail=vid_id, dry_run=dry_run)
                else:
                    any_failure = True

    def _sha256_file(fpath):
        if not fpath or not os.path.exists(fpath):
            return None
        h = hashlib.sha256()
        with open(fpath, "rb") as hf:
            for chunk in iter(lambda: hf.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()

    commit_sha = os.environ.get("GITHUB_SHA") or subprocess.run(["git", "rev-parse", "HEAD"], cwd=BASE_DIR, capture_output=True, text=True).stdout.strip()
    run_id = os.environ.get("GITHUB_RUN_ID") or exec_id or f"local_{date_compact}"
    now_iso_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    for qr_item in quality_reports:
        ep = qr_item.get("id")
        mp4_p = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{ep}.mp4")
        wav_p = os.path.join(BASE_DIR, "Viral_Clips", "Auto_Daily_Shorts", f"{ep}_clean_voice.wav")
        qr_item["run_id"] = run_id
        qr_item["commit_sha"] = commit_sha
        qr_item["evaluated_at_utc"] = now_iso_utc
        qr_item["video_hash"] = _sha256_file(mp4_p)
        qr_item["audio_hash"] = _sha256_file(wav_p)

    save_json_file(QUALITY_REPORTS_FILE, {"generated_at": now_iso_utc, "run_id": run_id, "commit_sha": commit_sha, "reports": quality_reports})
    save_json_file(ACOUSTIC_VALIDATION_FILE, {"generated_at": now_iso_utc, "run_id": run_id, "commit_sha": commit_sha, "reports": [{"id": r.get("id"), "run_id": run_id, "commit_sha": commit_sha, "audio_hash": r.get("audio_hash"), "acoustic": r.get("acoustic")} for r in quality_reports]})
    all_claims = {spec["id"]: spec.get("claim_verifications", []) for spec, _, _, _ in jobs}
    save_json_file(CLAIM_VERIFICATION_FILE, {"generated_at": now_iso_utc, "run_id": run_id, "episodes": all_claims})
    if execution_mode == "single_slot" and any_failure and not dry_run:
        update_slot_reservation(date_compact, slot_id, exec_id, "FAILED", detail="Quality gate or upload failed", dry_run=dry_run)
    if not dry_run:
        persist_durable_state(upload_state, used_set, content_history)

    llm_usage = get_llm_usage_stats()
    export_llm_consumption_report(os.path.join(BASE_DIR, "reports", "v2.3.4_final_acceptance", "LLM_REQUEST_CONSUMPTION.json"))
    log(f"LLM Usage Summary: total_requests={llm_usage['total_requests']} cache_hits={llm_usage.get('cache_hits', 0)} est_tokens={llm_usage.get('est_prompt_tokens', 0) + llm_usage.get('est_completion_tokens', 0)} providers={llm_usage['providers']}")
    if any_failure:
        log("Pipeline completed with one or more blocked/failed items.")
        sys.exit(1)
    log("V2.3.4.1 Pipeline finished cleanly!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Render & run Quality Gate without uploading publicly")
    parser.add_argument("--strict-eval", action="store_true", help="Require mandatory LLM & acoustic evaluations during dry-run")
    parser.add_argument("--plan-only", action="store_true", help="Preview selected stories without rendering")
    parser.add_argument("--resume-slots", action="store_true", help="Dev-mode only: reuse matching PASSED slot checkpoints")
    parser.add_argument("--slot-filter", type=str, default=None, help="Dev-mode only: comma-separated slot indices or IDs to run")
    parser.add_argument("--execution-mode", type=str, default="full_batch", choices=["full_batch", "single_slot"], help="Run single_slot or full_batch")
    parser.add_argument("--slot-id", type=str, default=None, help="Target slot_id when --execution-mode=single_slot")
    parser.add_argument("--schedule-version", type=str, default=None, help="Expected publication_schedule.json version")
    parser.add_argument("--target-date", type=str, default=None, help="Target date in Asia/Kolkata (YYYY-MM-DD)")
    parser.add_argument("--publish-offset-hours", type=float, default=0.0, help="Deprecated relative offset (use --publish-time-ist)")
    parser.add_argument("--publish-time-ist", type=str, default="17:00", help="Absolute daily target publish time in Asia/Kolkata (HH:MM)")
    args = parser.parse_args()
    run_cycle(
        dry_run=args.dry_run, plan_only=args.plan_only, publish_offset_hours=args.publish_offset_hours,
        publish_time_ist=args.publish_time_ist, strict_eval=args.strict_eval, resume_slots=args.resume_slots,
        slot_filter=args.slot_filter, execution_mode=args.execution_mode, slot_id=args.slot_id,
        schedule_version=args.schedule_version, target_date=args.target_date,
    )
