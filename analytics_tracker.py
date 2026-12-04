import csv
import datetime
import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
HISTORY_PATH = os.path.join(META_DIR, "performance_history.json")
STUDIO_CSV_PATH = os.path.join(META_DIR, "studio_export.csv")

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

def record_published_metadata(video_id, category, template, anim_mode, duration_sec, hook_text, cta_text):
    """Log known local publishing attributes without fabricating unavailable analytics."""
    hist = load_history()
    hist["videos"].append({
        "video_id": video_id,
        "category": category,
        "template": template,
        "anim_mode": anim_mode,
        "duration_sec": round(float(duration_sec), 2),
        "hook": hook_text,
        "cta": cta_text,
        "published_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "metrics": None,  # Populated only from real YouTube Analytics API or Studio CSV export
    })
    hist["videos"] = hist["videos"][-500:]
    save_history(hist)

def import_studio_csv(csv_path=STUDIO_CSV_PATH):
    """Ingest real YouTube Studio CSV export (Views, Average view duration, Likes, Comments, etc.)."""
    if not os.path.exists(csv_path):
        return {"imported": 0, "status": "NO_STUDIO_CSV_FOUND"}
    hist = load_history()
    by_id = {v["video_id"]: v for v in hist["videos"] if v.get("video_id")}
    imported = 0
    with open(csv_path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            vid = (row.get("Content") or row.get("Video ID") or "").strip()
            if vid in by_id:
                by_id[vid]["metrics"] = {k: v for k, v in row.items() if v}
                imported += 1
    save_history(hist)
    return {"imported": imported, "status": "OK"}
