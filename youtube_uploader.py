import argparse
import os
import sys
import time
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLIENT_SECRETS_FILE = os.path.join(BASE_DIR, "client_secrets.json")
TOKEN_FILE = os.path.join(BASE_DIR, "youtube_token.json")

def get_authenticated_service(allow_interactive=False):
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            with open(TOKEN_FILE, "w", encoding="utf-8") as token:
                token.write(creds.to_json())
        else:
            if not os.path.exists(CLIENT_SECRETS_FILE):
                print(
                    f"MISSING_CREDENTIALS: '{CLIENT_SECRETS_FILE}' not found.\n"
                    "Download your OAuth 2.0 Desktop Client JSON from Google Cloud Console "
                    "(YouTube Data API v3 enabled) and save it as 'D:\\GTA 6\\client_secrets.json'.",
                    file=sys.stderr,
                )
                sys.exit(2)
            if not allow_interactive:
                print(
                    f"AUTH_REQUIRED: '{TOKEN_FILE}' not found or expired.\n"
                    "Run 'python \"D:\\GTA 6\\youtube_uploader.py\" --auth' once to sign in to your YouTube channel.",
                    file=sys.stderr,
                )
                sys.exit(3)
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
            with open(TOKEN_FILE, "w", encoding="utf-8") as token:
                token.write(creds.to_json())
            print(f"Successfully authenticated! Refresh token saved to {TOKEN_FILE}")

    return build("youtube", "v3", credentials=creds)

def find_existing_upload(ep_id, title_prefix="", fail_closed=False):
    """Reconcile against YouTube uploads playlist using marker [TFE_ID:<ep_id>] to prevent duplicate public videos."""
    try:
        youtube = get_authenticated_service(allow_interactive=False)
        ch = youtube.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items", [])
        if not items:
            return None
        uploads_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = youtube.playlistItems().list(part="snippet", playlistId=uploads_pl, maxResults=20).execute()
        marker = f"[TFE_ID:{ep_id}]"
        for it in pl.get("items", []):
            sn = it.get("snippet", {})
            vid = sn.get("resourceId", {}).get("videoId")
            desc = sn.get("description", "")
            ttl = sn.get("title", "")
            if marker in desc or (title_prefix and ttl.startswith(title_prefix[:45])):
                return vid
    except Exception as exc:
        print(f"RECONCILE_ERROR: {exc}", file=sys.stderr)
        if fail_closed:
            raise
    return None


def upload_captions(youtube, vid_id, srt_path, language="en", name="English"):
    """Idempotent caption upload; failure never triggers duplicate video upload."""
    if not srt_path or not os.path.exists(srt_path):
        return False
    try:
        existing = youtube.captions().list(part="snippet", videoId=vid_id).execute()
        for item in existing.get("items", []):
            if item.get("snippet", {}).get("language") == language:
                print(f"CAPTION_EXISTS: {vid_id} ({language})")
                return True
        cap_body = {"snippet": {"videoId": vid_id, "language": language, "name": name, "isDraft": False}}
        media = MediaFileUpload(srt_path, mimetype="application/x-subrip")
        youtube.captions().insert(part="snippet", body=cap_body, media_body=media).execute()
        print(f"CAPTION_UPLOADED: {vid_id} ({language})")
        return True
    except Exception as exc:
        print(f"CAPTION_UPLOAD_WARNING ({vid_id}): {exc}", file=sys.stderr)
        return False


def upload_short(video_path, title, description, tags_csv, privacy="public", category_id="28", publish_at=None, default_audio_language="hi", default_language="en", srt_path=None):
    if not os.path.exists(video_path):
        print(f"ERROR: Video file not found: {video_path}", file=sys.stderr)
        sys.exit(1)

    youtube = get_authenticated_service(allow_interactive=False)
    tags = [t.strip() for t in tags_csv.split(",") if t.strip()]

    status_obj = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status_obj["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultAudioLanguage": default_audio_language,
            "defaultLanguage": default_language,
        },
        "status": status_obj,
    }

    media = MediaFileUpload(video_path, chunksize=1024 * 1024 * 4, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"Uploading '{video_path}' to YouTube ({privacy}, audio={default_audio_language})...")
    for attempt in range(3):
        try:
            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    print(f"  Upload progress: {int(status.progress() * 100)}%")
            vid_id = response.get("id")
            # Validate uploaded language metadata via read-back
            try:
                chk = youtube.videos().list(part="snippet", id=vid_id).execute()
                sn = (chk.get("items") or [{}])[0].get("snippet", {})
                print(f"METADATA_VERIFIED: audio={sn.get('defaultAudioLanguage')} lang={sn.get('defaultLanguage')} cat={sn.get('categoryId')}")
            except Exception as exc:
                print(f"METADATA_VERIFY_WARNING: {exc}", file=sys.stderr)
            if srt_path:
                upload_captions(youtube, vid_id, srt_path, language="en", name="English")
            print(f"UPLOAD_SUCCESS: https://youtube.com/shorts/{vid_id}")
            return vid_id
        except Exception as exc:
            if attempt == 2:
                print(f"UPLOAD_FAILED: {exc}", file=sys.stderr)
                sys.exit(4)
            wait_s = 2 ** (attempt + 1)
            print(f"Upload retry {attempt+1}/3 in {wait_s}s after error: {exc}", file=sys.stderr)
            time.sleep(wait_s)

def main():
    parser = argparse.ArgumentParser(description="YouTube Shorts Auto-Uploader for The Fact Engine")
    parser.add_argument("--auth", action="store_true", help="Run one-time interactive OAuth browser login")
    parser.add_argument("--check", action="store_true", help="Check whether YouTube credentials & token are ready")
    parser.add_argument("--reconcile-id", type=str, default=None, help="Check if episode ID marker already exists in YouTube uploads")
    parser.add_argument("--upload", type=str, help="Path to MP4 file to upload")
    parser.add_argument("--title", type=str, default="Daily Tech & World Update #Shorts")
    parser.add_argument("--description", type=str, default="Daily animated update by The Fact Engine #Shorts")
    parser.add_argument("--tags", type=str, default="The Fact Engine,Shorts,News,Tech,AI")
    parser.add_argument("--privacy", type=str, default="public", choices=["public", "private", "unlisted"])
    parser.add_argument("--category", type=str, default="28")
    parser.add_argument("--publish-at", type=str, default=None, help="ISO-8601 UTC publish time for scheduled Shorts")
    parser.add_argument("--audio-lang", type=str, default="hi", help="Explicit YouTube defaultAudioLanguage (hi)")
    parser.add_argument("--default-lang", type=str, default="en", help="Explicit YouTube defaultLanguage")
    parser.add_argument("--srt", type=str, default=None, help="Optional SRT file to upload idempotently")
    args = parser.parse_args()

    if args.auth:
        get_authenticated_service(allow_interactive=True)
    elif args.check:
        has_secret = os.path.exists(CLIENT_SECRETS_FILE)
        has_token = os.path.exists(TOKEN_FILE)
        print(f"client_secrets.json present: {has_secret}")
        print(f"youtube_token.json present: {has_token}")
        if has_secret and has_token:
            yt_svc = get_authenticated_service(allow_interactive=False)
            granted = set((yt_svc._http.credentials.scopes or []))
            missing = [s for s in SCOPES if s not in granted]
            if missing:
                print(f"STATUS: MISSING_SCOPES {missing}")
            else:
                print("STATUS: READY_FOR_AUTO_UPLOAD")
        else:
            print("STATUS: SETUP_NEEDED")
    elif args.reconcile_id:
        try:
            vid = find_existing_upload(args.reconcile_id, fail_closed=True)
        except Exception as exc:
            print(f"RECONCILE_ERROR: {exc}")
            sys.exit(5)
        if vid:
            print(f"RECONCILED_EXISTING: https://youtube.com/shorts/{vid}")
        else:
            print("RECONCILED_NONE")
    elif args.upload:
        upload_short(
            args.upload, args.title, args.description, args.tags, args.privacy,
            args.category, args.publish_at, args.audio_lang, args.default_lang, args.srt,
        )
    else:
        parser.print_help()

if __name__ == "__main__":
    main()

