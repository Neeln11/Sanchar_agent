# YouTube Caption Permission Report (V2.3.4.2)

## 1. Root Cause of `403 CAPTION_UPLOAD_WARNING`
In `youtube_uploader.py` (lines 11–15), the OAuth 2.0 `SCOPES` list currently includes only:
- `https://www.googleapis.com/auth/youtube.upload`
- `https://www.googleapis.com/auth/youtube.readonly`
- `https://www.googleapis.com/auth/yt-analytics.readonly`

The YouTube Data API v3 `captions.list` and `captions.insert` endpoints called in `upload_captions()` (`youtube_uploader.py`, lines 79–96) require the `https://www.googleapis.com/auth/youtube.force-ssl` scope. Because `youtube_token.json` was authorized without `youtube.force-ssl`, caption API calls return HTTP 403 (`CAPTION_UPLOAD_WARNING`).

## 2. Production Impact & Current Safeguards
- **Non-fatal handling:** `upload_captions()` catches the exception and logs `CAPTION_UPLOAD_WARNING`, so it does not trigger duplicate video uploads or block already-uploaded Shorts.
- **Burned-in captions:** Every rendered Short includes burned-in on-screen captions rendered directly into the video frames by `auto_news_engine.py`, so viewer readability is preserved even when the SRT track upload is skipped.

## 3. Safe Reauthorization Procedure (Requires Owner Approval)
Do **not** revoke or overwrite the live `youtube_token.json` or GitHub `YOUTUBE_TOKEN_JSON` secret without explicit owner approval, as doing so invalidates the existing refresh token if interrupted.

When ready to enable SRT caption track uploads:
1. Add `"https://www.googleapis.com/auth/youtube.force-ssl"` to `SCOPES` in `youtube_uploader.py`.
2. Run `python youtube_uploader.py --auth` locally and complete the OAuth consent flow for `@thefact-engine`.
3. Update the `YOUTUBE_TOKEN_JSON` GitHub Actions repository secret with the refreshed JSON token.
4. Verify with a single unlisted/dry-run-safe caption check before enabling in live production.
