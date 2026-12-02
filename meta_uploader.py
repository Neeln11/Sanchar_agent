import argparse
import json
import os
import sys
import time
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "meta_config.json")
GRAPH_BASE = "https://graph.facebook.com/v21.0"

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return None
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def check_status():
    cfg = load_config()
    if not cfg:
        print("meta_config.json present: False")
        print("STATUS: SETUP_NEEDED")
        print(
            "Missing D:\\GTA 6\\meta_config.json. Required fields:\n"
            '  {"page_id": "...", "ig_user_id": "...", "access_token": "...", "public_base_url": "https://..."}'
        )
        return False
    missing = [k for k in ("page_id", "access_token") if not cfg.get(k)]
    print(f"meta_config.json present: True | missing required keys: {missing}")
    print(f"Instagram Business ID configured: {bool(cfg.get('ig_user_id'))}")
    print(f"Public Video URL base configured (needed for IG Reels API): {bool(cfg.get('public_base_url'))}")
    if missing:
        print("STATUS: SETUP_NEEDED")
        return False
    print("STATUS: READY")
    return True

def upload_facebook_reel(video_path, description, cfg):
    page_id = cfg["page_id"]
    token = cfg["access_token"]

    # Step 1: Initialize upload session
    init_resp = requests.post(
        f"{GRAPH_BASE}/{page_id}/video_reels",
        data={"upload_phase": "start", "access_token": token},
        timeout=30,
    ).json()
    if "video_id" not in init_resp:
        print(f"FB_REEL_ERROR (start): {init_resp}", file=sys.stderr)
        return None

    video_id = init_resp["video_id"]
    upload_url = init_resp["upload_url"]

    # Step 2: Upload binary file
    file_size = os.path.getsize(video_path)
    with open(video_path, "rb") as vf:
        up_resp = requests.post(
            upload_url,
            headers={
                "Authorization": f"OAuth {token}",
                "offset": "0",
                "file_size": str(file_size),
            },
            data=vf,
            timeout=120,
        ).json()
    if not up_resp.get("success"):
        print(f"FB_REEL_ERROR (upload): {up_resp}", file=sys.stderr)
        return None

    # Step 3: Publish Reel
    fin_resp = requests.post(
        f"{GRAPH_BASE}/{page_id}/video_reels",
        data={
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": description,
            "access_token": token,
        },
        timeout=30,
    ).json()
    print(f"FB_REEL_SUCCESS: video_id={video_id} | resp={fin_resp}")
    return video_id

def upload_instagram_reel(video_filename, caption, cfg):
    ig_id = cfg.get("ig_user_id")
    token = cfg.get("access_token")
    base_url = (cfg.get("public_base_url") or "").rstrip("/")
    if not ig_id or not base_url:
        print("IG_REEL_SKIPPED: 'ig_user_id' and HTTPS 'public_base_url' are required by Instagram Graph API.", file=sys.stderr)
        return None

    video_url = f"{base_url}/{video_filename}"
    create_resp = requests.post(
        f"{GRAPH_BASE}/{ig_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=30,
    ).json()
    if "id" not in create_resp:
        print(f"IG_REEL_ERROR (create): {create_resp}", file=sys.stderr)
        return None

    creation_id = create_resp["id"]
    # Wait for processing
    for _ in range(20):
        st = requests.get(
            f"{GRAPH_BASE}/{creation_id}",
            params={"fields": "status_code", "access_token": token},
            timeout=15,
        ).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            print(f"IG_REEL_ERROR (processing): {st}", file=sys.stderr)
            return None
        time.sleep(3)

    pub_resp = requests.post(
        f"{GRAPH_BASE}/{ig_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=30,
    ).json()
    print(f"IG_REEL_SUCCESS: {pub_resp}")
    return pub_resp.get("id")

def main():
    parser = argparse.ArgumentParser(description="Facebook & Instagram Reels Auto-Uploader")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--upload", type=str, help="Path to MP4 video")
    parser.add_argument("--caption", type=str, default="Daily Tech & World Update #Reels")
    args = parser.parse_args()

    if args.check:
        check_status()
    elif args.upload:
        cfg = load_config()
        if not cfg or not cfg.get("page_id") or not cfg.get("access_token"):
            print("MISSING_META_CONFIG: Save Facebook Page ID & Token to D:\\GTA 6\\meta_config.json", file=sys.stderr)
            sys.exit(2)
        upload_facebook_reel(args.upload, args.caption, cfg)
        upload_instagram_reel(os.path.basename(args.upload), args.caption, cfg)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

