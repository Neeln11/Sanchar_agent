"""
V2.3.4.1 Automatic Analytics Collector (Phase 5).
Lightweight, zero-LLM collector using YouTube Data API v3 (cumulative counters) and
YouTube Analytics API v2 (detailed retention, engagedViews, shares, subscribers).
Records exact observed_at_utc, video_age_hours, and reporting_granularity without
fabricating missing metrics or backfilling missed 1h/6h windows.
"""

import argparse
import datetime
import json
import os
import time
from zoneinfo import ZoneInfo

from schedule_manager import atomic_write_json, load_json_safe

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
META_DIR = os.path.join(BASE_DIR, "Viral_Clips", "Metadata")
HISTORY_PATH = os.path.join(META_DIR, "performance_history.json")
MANUAL_HEATMAP_PATH = os.path.join(META_DIR, "audience_heatmap_manual.json")
ANALYTICS_CACHE_PATH = os.path.join(META_DIR, "analytics_api_cache.json")
TOKEN_FILE = os.path.join(BASE_DIR, "youtube_token.json")

IST_TZ = ZoneInfo("Asia/Kolkata")
UTC_TZ = datetime.timezone.utc

# Observation windows in hours with max allowable capture tolerance (so late snapshots aren't mislabeled)
TARGET_WINDOWS = [
    ("1h", 1.0, 2.5),
    ("6h", 6.0, 10.0),
    ("24h", 24.0, 36.0),
    ("72h", 72.0, 96.0),
    ("7d", 168.0, 240.0),
]


def classify_observation_window(video_age_hours):
    """Map actual video age in hours to the appropriate target window, or 'late_mature' / 'pre_window'."""
    if video_age_hours is None or video_age_hours < 0:
        return "pre_window"
    for label, min_h, max_h in TARGET_WINDOWS:
        if min_h <= video_age_hours <= max_h:
            return label
    if video_age_hours < 1.0:
        return "pre_window"
    return "mature_archive"


def load_manual_audience_heatmap(path=MANUAL_HEATMAP_PATH):
    """Load optional manual YouTube Studio heatmap JSON without browser scraping."""
    if not os.path.exists(path):
        return {"available": False, "source": "NONE", "hours_ist": {}}
    data = load_json_safe(path, {})
    hours = data.get("hours_ist") if isinstance(data, dict) else None
    if not isinstance(hours, dict) or not hours:
        return {"available": False, "source": "INVALID_MANUAL_FILE", "hours_ist": {}}
    return {
        "available": True,
        "source": "MANUAL_YOUTUBE_STUDIO_HEATMAP",
        "updated_at": data.get("updated_at"),
        "hours_ist": hours,
    }


def _retry_api_call(fn, max_attempts=3, base_delay=1.5):
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            msg = str(exc).lower()
            if "403" in msg or "accessnotconfigured" in msg or "401" in msg or "invalid_grant" in msg:
                raise
            if attempt < max_attempts:
                time.sleep(base_delay * attempt)
    raise last_exc


def get_pending_observation_video_ids(history_path=HISTORY_PATH, now_utc=None):
    """Return video IDs from history that still have pending observation windows (< 10 days old or missing 7d snapshot)."""
    cur_utc = now_utc or datetime.datetime.now(UTC_TZ)
    hist = load_json_safe(history_path, {"videos": []})
    pending = []
    for v in hist.get("videos", []):
        if not isinstance(v, dict) or not v.get("video_id"):
            continue
        if v.get("availability_status") == "DELETED_OR_INACCESSIBLE":
            continue
        snaps = v.get("snapshots") or {}
        if "7d" in snaps:
            continue
        pub_str = v.get("published_utc")
        if pub_str:
            try:
                pdt = datetime.datetime.fromisoformat(str(pub_str).replace("Z", "+00:00"))
                if (cur_utc - pdt).total_seconds() <= 10 * 86400:
                    pending.append(v["video_id"])
                    continue
            except Exception:
                pass
        if v.get("analytics_status") in ("PENDING", "DELAYED_OR_PENDING"):
            pending.append(v["video_id"])
    return pending


def collect_channel_analytics(
    video_ids=None,
    dry_run=False,
    max_videos=50,
    now_utc=None,
    token_file=TOKEN_FILE,
    history_path=HISTORY_PATH,
    cache_ttl_minutes=30,
):
    """
    Collect supported YouTube Data API v3 & Analytics API v2 metrics.
    Never fabricates missing metrics (keeps None) and never mutates production state in dry_run.
    """
    cur_utc = now_utc or datetime.datetime.now(UTC_TZ)
    obs_iso = cur_utc.isoformat()

    if not os.path.exists(token_file):
        return {"status": "AUTH_REQUIRED", "detail": "youtube_token.json missing", "observed_at_utc": obs_iso, "updated_count": 0}

    # Check short-TTL cache to save quota on repeated calls
    cache = load_json_safe(ANALYTICS_CACHE_PATH, {})
    if cache.get("cached_at_utc") and not video_ids:
        try:
            cdt = datetime.datetime.fromisoformat(cache["cached_at_utc"])
            if (cur_utc - cdt).total_seconds() < cache_ttl_minutes * 60 and cache.get("result"):
                cached = dict(cache["result"])
                cached["from_cache"] = True
                return cached
        except Exception:
            pass

    try:
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(token_file)
        yt = build("youtube", "v3", credentials=creds)
        ya = build("youtubeAnalytics", "v2", credentials=creds)

        # 1. Discover uploads if video_ids not explicitly provided, plus any pending-window videos
        target_ids = list(video_ids) if video_ids else []
        if not target_ids:
            ch = _retry_api_call(lambda: yt.channels().list(part="contentDetails", mine=True).execute())
            items = ch.get("items") or []
            if items:
                uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
                next_pt = None
                while len(target_ids) < max_videos:
                    page_sz = min(50, max_videos - len(target_ids))
                    pl_res = _retry_api_call(lambda pt=next_pt, sz=page_sz: yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=sz, pageToken=pt).execute())
                    for it in pl_res.get("items", []):
                        vid = it["contentDetails"]["videoId"]
                        if vid not in target_ids:
                            target_ids.append(vid)
                    next_pt = pl_res.get("nextPageToken")
                    if not next_pt:
                        break
            for pvid in get_pending_observation_video_ids(history_path=history_path, now_utc=cur_utc):
                if pvid not in target_ids:
                    target_ids.append(pvid)

        # 2. Fetch Data API metadata + public cumulative counters
        meta_by_vid = {}
        for i in range(0, len(target_ids), 50):
            chunk = target_ids[i:i + 50]
            if not chunk:
                continue
            vres = _retry_api_call(lambda c=chunk: yt.videos().list(part="snippet,contentDetails,statistics,status", id=",".join(c)).execute())
            for v in vres.get("items", []):
                meta_by_vid[v["id"]] = v

        # 3. Fetch YouTube Analytics API v2 cumulative per-video metrics (daily granularity)
        end_dt = cur_utc.strftime("%Y-%m-%d")
        ya_base = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,comments,shares,subscribersGained,subscribersLost"
        engaged_supported = False
        try:
            ya_res = _retry_api_call(lambda: ya.reports().query(
                ids="channel==MINE", startDate="2024-01-01", endDate=end_dt,
                dimensions="video", metrics=ya_base + ",engagedViews", sort="-views", maxResults=200,
            ).execute())
            engaged_supported = True
        except Exception:
            ya_res = _retry_api_call(lambda: ya.reports().query(
                ids="channel==MINE", startDate="2024-01-01", endDate=end_dt,
                dimensions="video", metrics=ya_base, sort="-views", maxResults=200,
            ).execute())

        ya_headers = [c["name"] for c in ya_res.get("columnHeaders", [])]
        ya_by_vid = {dict(zip(ya_headers, r)).get("video"): dict(zip(ya_headers, r)) for r in ya_res.get("rows", [])}

    except Exception as exc:
        msg = str(exc)
        status = "API_ERROR"
        if "quotaExceeded" in msg or "429" in msg:
            status = "QUOTA_EXHAUSTED"
        elif "403" in msg or "accessNotConfigured" in msg:
            status = "API_DISABLED"
        elif "401" in msg or "invalid_grant" in msg:
            status = "AUTH_REQUIRED"
        return {"status": status, "detail": msg[:240], "observed_at_utc": obs_iso, "updated_count": 0}

    hist = load_json_safe(history_path, {"videos": [], "last_updated": None})
    by_vid = {v["video_id"]: v for v in hist.get("videos", []) if isinstance(v, dict) and v.get("video_id")}

    updated_records = []
    for vid in target_ids:
        vm = meta_by_vid.get(vid)
        ya_row = ya_by_vid.get(vid)
        existing = by_vid.get(vid, {"video_id": vid, "snapshots": {}})

        if vm is None:
            # Video deleted or inaccessible
            existing["availability_status"] = "DELETED_OR_INACCESSIBLE"
            existing["last_checked_utc"] = obs_iso
            by_vid[vid] = existing
            continue

        sn = vm.get("snippet", {})
        st = vm.get("status", {})
        stats = vm.get("statistics", {})
        pub_utc_str = sn.get("publishedAt") or existing.get("published_utc")
        age_hours = None
        pub_hour_ist = None
        pub_day_ist = None
        if pub_utc_str:
            pub_dt = datetime.datetime.fromisoformat(pub_utc_str.replace("Z", "+00:00"))
            age_hours = round(max(0.0, (cur_utc - pub_dt).total_seconds() / 3600.0), 2)
            pub_ist = pub_dt.astimezone(IST_TZ)
            pub_hour_ist = pub_ist.hour
            pub_day_ist = pub_ist.strftime("%A")

        window_label = classify_observation_window(age_hours)
        snapshot = {
            "observed_at_utc": obs_iso,
            "video_age_hours": age_hours,
            "window": window_label,
            "reporting_granularity": "analytics_daily_plus_data_api_realtime",
            "data_api_views": int(stats["viewCount"]) if "viewCount" in stats else None,
            "data_api_likes": int(stats["likeCount"]) if "likeCount" in stats else None,
            "data_api_comments": int(stats["commentCount"]) if "commentCount" in stats else None,
            "analytics_available": ya_row is not None,
            "analytics_views": ya_row.get("views") if ya_row else None,
            "engaged_views": ya_row.get("engagedViews") if (ya_row and engaged_supported) else None,
            "watch_time_minutes": ya_row.get("estimatedMinutesWatched") if ya_row else None,
            "avg_view_duration_sec": ya_row.get("averageViewDuration") if ya_row else None,
            "avg_percentage_viewed": ya_row.get("averageViewPercentage") if ya_row else None,
            "likes": ya_row.get("likes") if ya_row else None,
            "comments": ya_row.get("comments") if ya_row else None,
            "shares": ya_row.get("shares") if ya_row else None,
            "subscribers_gained": ya_row.get("subscribersGained") if ya_row else None,
            "subscribers_lost": ya_row.get("subscribersLost") if ya_row else None,
        }

        existing.setdefault("snapshots", {})
        # Only store under target window key if video age actually matches that window
        existing["snapshots"][window_label] = snapshot
        existing["title"] = sn.get("title") or existing.get("title")
        existing["privacy_status"] = st.get("privacyStatus")
        existing["published_utc"] = pub_utc_str
        existing["published_hour_ist"] = pub_hour_ist
        existing["published_day_ist"] = pub_day_ist
        existing["latest_snapshot"] = snapshot
        existing["analytics_status"] = "AVAILABLE" if ya_row else "DELAYED_OR_PENDING"
        existing["availability_status"] = "ACTIVE"
        by_vid[vid] = existing
        updated_records.append(existing)

    result = {
        "status": "OK",
        "observed_at_utc": obs_iso,
        "engaged_views_supported": engaged_supported,
        "videos_inspected": len(target_ids),
        "analytics_rows_found": len(ya_by_vid),
        "updated_count": len(updated_records),
        "dry_run": dry_run,
        "from_cache": False,
    }

    if not dry_run:
        hist["videos"] = list(by_vid.values())[-500:]
        hist["last_updated"] = obs_iso
        atomic_write_json(history_path, hist)
        if not video_ids:
            atomic_write_json(ANALYTICS_CACHE_PATH, {"cached_at_utc": obs_iso, "result": result})

    return result


def _derive_aes_key(passphrase, salt):
    import hashlib
    if not passphrase or len(str(passphrase).strip()) < 8:
        raise ValueError("TFE_ANALYTICS_ENC_KEY must be set (>= 8 chars) for analytics encryption")
    return hashlib.pbkdf2_hmac("sha256", str(passphrase).encode("utf-8"), salt, 200_000, dklen=32)


def encrypt_analytics_file(plain_path, enc_path, passphrase):
    """Encrypt confidential analytics JSON using authenticated AES-256-GCM."""
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    with open(plain_path, "rb") as f:
        pt = f.read()
    salt = os.urandom(16)
    nonce = os.urandom(12)
    key = _derive_aes_key(passphrase, salt)
    ct = AESGCM(key).encrypt(nonce, pt, b"tfe-analytics-v1")
    payload = "v1:" + ":".join(base64.b64encode(x).decode("ascii") for x in (salt, nonce, ct))
    os.makedirs(os.path.dirname(os.path.abspath(enc_path)), exist_ok=True)
    with open(enc_path, "w", encoding="ascii") as f:
        f.write(payload)


def decrypt_analytics_file(enc_path, plain_path, passphrase):
    """Decrypt and authenticate analytics JSON (fails closed on wrong key or tampering)."""
    import base64
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    with open(enc_path, "r", encoding="ascii") as f:
        raw = f.read().strip()
    parts = raw.split(":")
    if len(parts) != 4 or parts[0] != "v1":
        raise ValueError("Unsupported encrypted analytics format")
    salt, nonce, ct = (base64.b64decode(p) for p in parts[1:])
    key = _derive_aes_key(passphrase, salt)
    pt = AESGCM(key).decrypt(nonce, ct, b"tfe-analytics-v1")
    os.makedirs(os.path.dirname(os.path.abspath(plain_path)), exist_ok=True)
    with open(plain_path, "wb") as f:
        f.write(pt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect YouTube Data & Analytics snapshots")
    parser.add_argument("--dry-run", action="store_true", help="Fetch read-only analytics without mutating performance_history.json")
    parser.add_argument("--max-videos", type=int, default=50)
    parser.add_argument("--decrypt-in", type=str, default=None, help="Encrypted .enc path to decrypt before collection")
    parser.add_argument("--encrypt-out", type=str, default=None, help="Encrypted .enc path to write after collection")
    args = parser.parse_args()
    enc_key = os.environ.get("TFE_ANALYTICS_ENC_KEY", "")
    if args.decrypt_in and os.path.exists(args.decrypt_in):
        decrypt_analytics_file(args.decrypt_in, HISTORY_PATH, enc_key)
    res = collect_channel_analytics(dry_run=args.dry_run, max_videos=args.max_videos)
    if args.encrypt_out and not args.dry_run and os.path.exists(HISTORY_PATH):
        encrypt_analytics_file(HISTORY_PATH, args.encrypt_out, enc_key)
    print(json.dumps(res, indent=2))
