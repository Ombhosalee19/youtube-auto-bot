"""
youtube_uploader.py - Uploads video to YouTube using YouTube Data API v3 with OAuth2
Includes retry logic, quota management, and proper error handling.
"""
import sys
import json
import time
import logging
from pathlib import Path

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

import config

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

# YouTube API quota: each upload costs ~1600 units out of 10,000 daily limit
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 10


def get_authenticated_service():
    """Authenticate with YouTube API using OAuth2. Opens browser on first run."""
    creds = None
    token_path = config.YOUTUBE_TOKEN_FILE

    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        except Exception as e:
            logger.warning(f"⚠️ Failed to load saved token: {e}")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                logger.info("🔄 YouTube token refreshed.")
            except Exception as e:
                logger.warning(f"⚠️ Token refresh failed: {e}")
                creds = None

        if not creds:
            secret_file = config.BASE_DIR / config.YOUTUBE_CLIENT_SECRET_FILE
            if not secret_file.exists():
                raise FileNotFoundError(
                    f"❌ YouTube client secret not found: {secret_file}\n"
                    "   Steps to fix:\n"
                    "   1. Go to https://console.cloud.google.com/\n"
                    "   2. Enable 'YouTube Data API v3'\n"
                    "   3. Create OAuth 2.0 credentials (Desktop App)\n"
                    "   4. Download the JSON and save as 'client_secret.json' in the project folder\n"
                    "   5. Add your Google account as a Test User in OAuth consent screen"
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
            creds = flow.run_local_server(port=0)
            logger.info("✅ YouTube authentication successful!")

        with open(token_path, "w") as f:
            f.write(creds.to_json())
        logger.info(f"💾 Token saved to {token_path}")

    return build(API_SERVICE_NAME, API_VERSION, credentials=creds)


def upload_video(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: Path = None,
    dry_run: bool = False,
) -> dict:
    """Upload video to YouTube with retry logic."""
    if dry_run:
        logger.info(f"🧪 DRY RUN: Would upload '{title}' ({video_path.name})")
        return {
            "id": "DRY_RUN_VIDEO_ID",
            "snippet": {"title": title},
            "status": {"uploadStatus": "uploaded"},
        }

    if not video_path.exists() or video_path.stat().st_size == 0:
        raise FileNotFoundError(f"❌ Video file not found or empty: {video_path}")

    size_mb = video_path.stat().st_size / (1024 * 1024)
    logger.info(f"📤 Uploading to YouTube: '{title}' ({size_mb:.1f} MB)")

    youtube = get_authenticated_service()

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:15],
            "categoryId": config.YT_CATEGORY_ID,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": config.YT_PRIVACY,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=5 * 1024 * 1024,
    )

    # Retry logic
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            request = youtube.videos().insert(
                part=",".join(body.keys()),
                body=body,
                media_body=media,
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    pct = int(status.progress() * 100)
                    logger.info(f"   ⬆️  Upload progress: {pct}%")

            video_id = response.get("id", "unknown")
            video_url = f"https://www.youtube.com/shorts/{video_id}"
            logger.info(f"✅ Video uploaded! {video_url}")

            # Upload thumbnail
            if thumbnail_path and thumbnail_path.exists():
                try:
                    youtube.thumbnails().set(
                        videoId=video_id,
                        media_body=MediaFileUpload(str(thumbnail_path), mimetype="image/jpeg"),
                    ).execute()
                    logger.info("🖼️  Thumbnail uploaded!")
                except Exception as e:
                    logger.warning(f"⚠️ Thumbnail upload failed: {e}")

            # Save upload result
            result_file = config.OUTPUT_DIR / "last_upload.json"
            with open(result_file, "w") as f:
                json.dump({"video_id": video_id, "url": video_url, "title": title}, f, indent=2)

            return response

        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504):
                logger.warning(f"⚠️ YouTube server error (attempt {attempt}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES:
                    time.sleep(RETRY_DELAY_SECONDS * attempt)
                    continue
            elif e.resp.status == 403:
                logger.error(
                    f"❌ YouTube API quota exceeded or access denied: {e}\n"
                    "   Daily quota is 10,000 units. Each upload uses ~1,600.\n"
                    "   Try again tomorrow or check your Google Cloud Console."
                )
                raise
            else:
                logger.error(f"❌ YouTube upload failed: {e}")
                raise
        except Exception as e:
            logger.error(f"❌ Upload error (attempt {attempt}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)
            else:
                raise

    raise RuntimeError("Upload failed after all retries")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    is_dry = "--dry-run" in sys.argv or "--test" in sys.argv

    video_path = config.OUTPUT_DIR / "final_video.mp4"
    result = upload_video(
        video_path=video_path,
        title="🤯 Mind-Blowing Facts You Never Knew! #shorts",
        description="Amazing facts that will blow your mind! #facts #didyouknow #shorts",
        tags=config.YT_DEFAULT_TAGS,
        dry_run=is_dry,
    )
    print(f"\n✅ Upload result:")
    print(json.dumps(result, indent=2))
