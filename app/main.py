from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pathlib import Path
import httpx

from app.config import get_settings
from app.services import quality_gate, render_text_video
from app.state import StateStore
from app.telegram import send_telegram_message
from app.youtube import search_topics, upload_video

settings = get_settings()
state = StateStore()
scheduler = AsyncIOScheduler(timezone=ZoneInfo(settings.tz))

app = FastAPI(
    title="Mobile YouTube Assistant",
    version="0.1.0",
)


class TopicRequest(BaseModel):
    query: str = Field(min_length=2, max_length=100)


class VideoDraft(BaseModel):
    title: str = Field(min_length=8, max_length=100)
    script: str = Field(min_length=100)
    rights_confirmed: bool = False
    privacy_status: str = "private"


class ScriptRequest(BaseModel):
    topic: str = Field(min_length=5, max_length=100)
    target_length_seconds: int = Field(default=45, ge=30, le=180)


async def send_morning_report() -> None:
    await send_telegram_message(
        settings.telegram_bot_token,
        settings.telegram_chat_id,
        f"Morning report: daily upload count is {state.upload_count_today()}/{settings.daily_upload_limit}.",
    )


async def send_evening_report() -> None:
    await send_telegram_message(
        settings.telegram_bot_token,
        settings.telegram_chat_id,
        f"Evening report: daily upload count is {state.upload_count_today()}/{settings.daily_upload_limit}.",
    )


@app.on_event("startup")
async def startup() -> None:
    scheduler.add_job(send_morning_report, "cron", hour=8, minute=0, id="morning")
    scheduler.add_job(send_evening_report, "cron", hour=20, minute=0, id="evening")
    if not scheduler.running:
        scheduler.start()


@app.on_event("shutdown")
async def shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown()


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "time": datetime.now(ZoneInfo(settings.tz)).isoformat()}


@app.post("/topics")
async def topics(request: TopicRequest) -> dict:
    try:
        return {"topics": search_topics(settings, request.query)}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.post("/draft/render")
async def render_draft(draft: VideoDraft) -> dict:
    passed, reason = quality_gate(draft.title, draft.script, draft.rights_confirmed)
    if not passed:
        state.record_job({"title": draft.title, "status": "paused", "reason": reason})
        raise HTTPException(status_code=422, detail=reason)
    try:
        video = render_text_video(draft.title, draft.script)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail="FFmpeg is not installed") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Rendering failed: {exc}") from exc
    state.record_job({"title": draft.title, "status": "rendered", "path": str(video)})
    return {"status": "rendered", "path": str(video)}


@app.post("/draft/generate")
async def generate_draft(request: ScriptRequest) -> dict:
    if not settings.openai_api_key:
        script = (
            f"{request.topic} is changing quickly. Here are the three most important points "
            "to understand: first, verify the source and date before acting; second, compare "
            "multiple independent sources; third, separate tested facts from predictions. "
            "This short update is for education and does not make an earnings guarantee."
        )
        return {"title": f"{request.topic}: 3 Key Facts", "script": script, "source": "template"}

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={
                "model": settings.openai_model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Write an original, accurate YouTube short script. "
                            "No fabricated facts, copyright copying, or earnings guarantees."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"Topic: {request.topic}\n"
                            f"Target length: about {request.target_length_seconds} seconds."
                        ),
                    },
                ],
                "temperature": 0.5,
            },
        )
    if not response.is_success:
        raise HTTPException(status_code=502, detail="Script generation provider failed")
    content = response.json()["choices"][0]["message"]["content"].strip()
    title = content.splitlines()[0][:100].strip("# ")
    script = "\n".join(content.splitlines()[1:]).strip() or content
    return {"title": title, "script": script, "source": "openai"}


@app.post("/draft/upload")
async def upload_draft(draft: VideoDraft, video_path: str) -> dict:
    passed, reason = quality_gate(draft.title, draft.script, draft.rights_confirmed)
    if not passed:
        raise HTTPException(status_code=422, detail=reason)
    if state.upload_count_today() >= settings.daily_upload_limit:
        raise HTTPException(status_code=429, detail="Daily upload limit reached")

    privacy = settings.default_video_privacy
    if draft.privacy_status == "public":
        if not settings.allow_public_upload:
            raise HTTPException(
                status_code=403,
                detail="Public publishing is disabled; use private or unlisted pilot mode",
            )
        privacy = "public"

    path = Path(video_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Rendered video file not found")
    try:
        video_id = upload_video(
            settings,
            path,
            draft.title,
            draft.script,
            privacy,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    count = state.increment_upload()
    state.record_job(
        {
            "title": draft.title,
            "status": "uploaded",
            "video_id": video_id,
            "privacy": privacy,
        }
    )
    return {"status": "uploaded", "video_id": video_id, "uploads_today": count}


@app.get("/status")
async def status() -> dict:
    return {
        "uploads_today": state.upload_count_today(),
        "daily_upload_limit": settings.daily_upload_limit,
        "allow_public_upload": settings.allow_public_upload,
        "default_video_privacy": settings.default_video_privacy,
    }
