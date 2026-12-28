from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from app.config import Settings


def search_topics(settings: Settings, query: str, max_results: int = 10) -> list[dict]:
    if not settings.youtube_api_key:
        raise RuntimeError("YOUTUBE_API_KEY is not configured")
    youtube = build("youtube", "v3", developerKey=settings.youtube_api_key)
    response = (
        youtube.search()
        .list(part="snippet", q=query, type="video", order="viewCount", maxResults=max_results)
        .execute()
    )
    return [
        {
            "video_id": item["id"]["videoId"],
            "title": item["snippet"]["title"],
            "channel": item["snippet"]["channelTitle"],
            "published_at": item["snippet"]["publishedAt"],
        }
        for item in response.get("items", [])
    ]


def upload_video(
    settings: Settings,
    video_path: Path,
    title: str,
    description: str,
    privacy_status: str,
) -> str:
    if not all(
        (
            settings.youtube_client_id,
            settings.youtube_client_secret,
            settings.youtube_refresh_token,
        )
    ):
        raise RuntimeError("YouTube OAuth credentials are not configured")
    if privacy_status not in {"private", "unlisted", "public"}:
        raise RuntimeError("Invalid privacy status")

    credentials = Credentials(
        token=None,
        refresh_token=settings.youtube_refresh_token,
        client_id=settings.youtube_client_id,
        client_secret=settings.youtube_client_secret,
        token_uri="https://oauth2.googleapis.com/token",
    )
    youtube = build("youtube", "v3", credentials=credentials)
    body = {
        "snippet": {
            "title": title,
            "description": description,
        },
        "status": {"privacyStatus": privacy_status, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]
