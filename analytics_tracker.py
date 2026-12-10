import argparse
import csv
import datetime
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
HISTORY_PATH = os.path.join(META_DIR, "performance_history.json")
STUDIO_CSV_PATH = os.path.join(META_DIR, "studio_export.csv")
TOKEN_FILE = os.path.join(BASE_DIR, "youtube_token.json")


def load_history():
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"videos": [], "last_updated": None}


def save_history(data):
    data["last_updated"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    os.makedirs(META_DIR, exist_ok=True)
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def record_published_metadata(
    video_id,
    category,
    template,
    anim_mode,
    duration_sec,
    hook_text,
    cta_text,
    hook_type="fact_lead",
    published_utc=None,
    story_count=1,
    editorial_version="v2.3",
):
    """Log known local publishing attributes without fabricating unavailable analytics."""
    hist = load_history()
    pub_ts = published_utc or datetime.datetime.now(datetime.timezone.utc).isoformat()
    entry = {
        "video_id": video_id,
        "category": category,
        "template": template,
        "anim_mode": anim_mode,
        "duration_sec": round(float(duration_sec), 2),
        "story_count": story_count,
        "editorial_version": editorial_version,
        "hook_type": hook_type,
        "hook": hook_text,
        "cta": cta_text,
        "published_utc": pub_ts,
        "snapshots": {},  # 24h, 48h, 72h, 7d snapshots
        "metrics": None,
        "analytics_status": "PENDING",
    }
    hist["videos"] = [v for v in hist["videos"] if v.get("video_id") != video_id]
    hist["videos"].append(entry)
    hist["videos"] = hist["videos"][-500:]
    save_history(hist)
    return entry


def fetch_youtube_analytics_api(video_ids, start_date="2026-12-01", end_date=None):
    """Query YouTube Analytics API v2 with explicit status handling (never fabricate metrics)."""
    if not os.path.exists(TOKEN_FILE):
        return {"status": "AUTH_REQUIRED", "rows": {}, "detail": "youtube_token.json missing"}
    end_dt = end_date or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError

        creds = Credentials.from_authorized_user_file(TOKEN_FILE)
        ya = build("youtubeAnalytics", "v2", credentials=creds)
        res = ya.reports().query(
            ids="channel==MINE",
            startDate=start_date,
            endDate=end_dt,
            dimensions="video",
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained",
            sort="-views",
            maxResults=50,
        ).execute()
        headers = [c["name"] for c in res.get("columnHeaders", [])]
        by_vid = {}
        for row in res.get("rows", []):
            rec = dict(zip(headers, row))
            vid = rec.get("video")
            if vid and (not video_ids or vid in video_ids):
                by_vid[vid] = rec
        return {"status": "AVAILABLE" if by_vid else "INSUFFICIENT_DATA", "rows": by_vid}
    except Exception as exc:
        msg = str(exc)
        if "accessNotConfigured" in msg or "403" in msg:
            return {"status": "API_DISABLED", "rows": {}, "detail": msg[:220]}
        if "invalid_grant" in msg or "401" in msg:
            return {"status": "AUTH_REQUIRED", "rows": {}, "detail": msg[:220]}
        if "not supported" in msg.lower():
            return {"status": "NOT_SUPPORTED", "rows": {}, "detail": msg[:220]}
        return {"status": "INSUFFICIENT_DATA", "rows": {}, "detail": msg[:220]}


def _normalize_studio_row(row):
    def _pick(*names):
        for n in names:
            if n in row and str(row[n]).strip() != "":
                return str(row[n]).strip()
        return None

    return {
        "views": _pick("Views", "views"),
        "engaged_views": _pick("Engaged views", "engaged_views"),
        "avg_view_duration": _pick("Average view duration", "avg_view_duration"),
        "avg_percentage_viewed": _pick("Average percentage viewed (%)", "Average percentage viewed", "avg_percentage_viewed"),
        "likes": _pick("Likes", "likes"),
        "comments": _pick("Comments", "comments"),
        "subscribers_gained": _pick("Subscribers", "Subscribers gained", "subscribers_gained"),
    }


def import_studio_csv(csv_path=STUDIO_CSV_PATH):
    if not os.path.exists(csv_path):
        return {"imported": 0, "status": "NO_STUDIO_CSV_FOUND"}
    hist = load_history()
    by_id = {v["video_id"]: v for v in hist["videos"] if v.get("video_id")}
    imported = 0
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            vid = (row.get("Content") or row.get("Video ID") or row.get("video_id") or "").strip()
            if vid in by_id:
                norm = _normalize_studio_row(row)
                norm["raw"] = {k: v for k, v in row.items() if v}
                by_id[vid]["metrics"] = norm
                by_id[vid]["analytics_status"] = "AVAILABLE"
                imported += 1
    save_history(hist)
    return {"imported": imported, "status": "OK"}


def strategy_readiness_status(min_days=14):
    hist = load_history()
    videos = hist.get("videos", [])
    if not videos:
        return {"ready": False, "days_collected": 0, "min_days": min_days, "videos_tracked": 0, "reason": "No production videos tracked yet"}
    dates = {v.get("published_utc", "")[:10] for v in videos if v.get("published_utc")}
    with_metrics = sum(1 for v in videos if v.get("metrics"))
    days_collected = len(dates)
    ready = days_collected >= min_days and with_metrics >= min_days * 2
    return {
        "ready": ready,
        "days_collected": days_collected,
        "min_days": min_days,
        "videos_tracked": len(videos),
        "videos_with_metrics": with_metrics,
        "reason": "Ready for strategy optimization" if ready else f"Collecting baseline ({days_collected}/{min_days} days)",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="The Fact Engine Analytics Tracker V2.3")
    parser.add_argument("--import-csv", type=str, nargs="?", const=STUDIO_CSV_PATH, help="Import YouTube Studio CSV export")
    parser.add_argument("--fetch-api", action="store_true", help="Query YouTube Analytics API v2")
    parser.add_argument("--status", action="store_true", help="Show 14-day strategy readiness status")
    args = parser.parse_args()
    if args.import_csv:
        print(json.dumps(import_studio_csv(args.import_csv), indent=2))
    if args.fetch_api:
        print(json.dumps(fetch_youtube_analytics_api(None), indent=2))
    if args.status or (not args.import_csv and not args.fetch_api):
        print(json.dumps(strategy_readiness_status(), indent=2))
