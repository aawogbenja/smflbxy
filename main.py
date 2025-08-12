
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional, Literal, Dict
import uuid
import datetime as dt

API_VERSION = "v1"
APP_NAME = "SMLFB Agent API"

ALLOWED_ORIGINS = [
    "https://smlfbxy.netlify.app",
    "http://localhost:5173",
]

app = FastAPI(
    title=APP_NAME,
    version=API_VERSION,
    description="Backend for SMLFB Agent: video → clips → scripts → SEO → thumbnails → calendar → queue → analytics",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ProcessRequest(BaseModel):
    video_url: HttpUrl
    max_clips: int = Field(3, ge=1, le=10)
    clip_length_seconds: int = Field(30, ge=5, le=180)
    brand: bool = True

class Clip(BaseModel):
    id: str
    start: float
    end: float
    caption: str
    preview_url: Optional[str] = None
    srt_url: Optional[str] = None

class ProcessResponse(BaseModel):
    job_id: str
    status: Literal["queued","processing","done","error"] = "done"
    source: str
    clips: List[Clip]

class ScriptRequest(BaseModel):
    video_url: Optional[HttpUrl] = None
    transcript: Optional[str] = None
    purpose: Literal["summary","voiceover","description"] = "summary"

class ScriptResponse(BaseModel):
    script: str
    outline: List[str]
    tips: List[str]

class SEORequest(BaseModel):
    topic: str
    platform: Literal["youtube","tiktok","instagram","shorts"] = "youtube"
    tone: Literal["educational","inspirational","entertaining","sales"] = "educational"
    keywords: List[str] = []

class SEOResponse(BaseModel):
    title: str
    description: str
    hashtags: List[str]
    tags: List[str]

class ThumbRequest(BaseModel):
    title: str
    format: Literal["youtube_16_9","vertical_9_16","square_1_1"] = "youtube_16_9"
    reuse_thumbnail_url: Optional[HttpUrl] = None

class ThumbVariant(BaseModel):
    label: str
    image_url: str

class ThumbResponse(BaseModel):
    variants: List[ThumbVariant]

class CalendarItem(BaseModel):
    id: str
    title: str
    platform: Literal["youtube","shorts","tiktok","instagram"]
    scheduled_at: dt.datetime
    clip_id: Optional[str] = None
    caption: Optional[str] = None
    seo_title: Optional[str] = None

class CalendarCreate(BaseModel):
    title: str
    platform: Literal["youtube","shorts","tiktok","instagram"]
    scheduled_at: dt.datetime
    clip_id: Optional[str] = None
    caption: Optional[str] = None
    seo_title: Optional[str] = None

class QueueItem(BaseModel):
    id: str
    platform: Literal["youtube","shorts","tiktok","instagram"]
    clip_url: str
    caption: str
    status: Literal["ready","posted","failed"] = "ready"

class AnalyticsSummary(BaseModel):
    period: Literal["7d","28d","90d"] = "28d"
    totals: Dict[str,int]
    top_clips: List[Dict[str, str]]

DB = {
    "clips": {},
    "calendar": {},
    "queue": {},
}

def _id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"

@app.get("/api/health")
def health():
    return {"ok": True, "name": APP_NAME, "version": API_VERSION}

@app.post("/api/process", response_model=ProcessResponse)
def process_video(req: ProcessRequest):
    job_id = _id("job")
    clips = []
    base_start = 15.0
    for i in range(req.max_clips):
        cid = _id("clip")
        start = base_start + i * (req.clip_length_seconds + 3)
        end = start + req.clip_length_seconds
        clip = Clip(
            id=cid,
            start=start,
            end=end,
            caption=f"Hook {i+1}: Key moment for social short.",
            preview_url=f"https://example.com/previews/{cid}.mp4",
            srt_url=f"https://example.com/captions/{cid}.srt",
        )
        DB["clips"][cid] = clip
        clips.append(clip)
    return ProcessResponse(job_id=job_id, status="done", source=str(req.video_url), clips=clips)

@app.post("/api/script", response_model=ScriptResponse)
def generate_script(req: ScriptRequest):
    outline = ["Hook", "Problem", "Value", "Call-to-Action"]
    tips = ["Keep first 2s punchy", "Add captions", "Front-load value"]
    script = (
        "Intro: Here's the fastest way to turn one long video into multiple viral clips.\n"
        "Step 1: Paste your link.\n"
        "Step 2: Pick the best moments.\n"
        "Step 3: Post everywhere with SEO.\n"
        "CTA: Try SMLFB Agent today."
    )
    return ScriptResponse(script=script, outline=outline, tips=tips)

@app.post("/api/seo", response_model=SEOResponse)
def generate_seo(req: SEORequest):
    base = req.topic.strip()[:60]
    title = f"{base} — in 60 seconds"
    description = f"{base} made simple. Learn, apply, and grow your channel. #{req.platform}"
    hashtags = [f"#{kw.replace(' ','')}" for kw in (req.keywords or ["Content","Shorts","Growth"])]
    tags = (req.keywords or ["content", "repurpose", "clips"])
    return SEOResponse(title=title, description=description, hashtags=hashtags, tags=tags)

@app.post("/api/thumbnail", response_model=ThumbResponse)
def generate_thumbnail(req: ThumbRequest):
    base = "https://placehold.co/1280x720?text="
    size_map = {
        "youtube_16_9": "1280x720",
        "vertical_9_16": "1080x1920",
        "square_1_1": "1080x1080",
    }
    size = size_map[req.format]
    variants = [
        ThumbVariant(label="Bold", image_url=f"https://placehold.co/{size}?text={req.title}+Bold"),
        ThumbVariant(label="Clean", image_url=f"https://placehold.co/{size}?text={req.title}+Clean"),
        ThumbVariant(label="High-Contrast", image_url=f"https://placehold.co/{size}?text={req.title}+Contrast"),
    ]
    return ThumbResponse(variants=variants)

@app.get("/api/calendar", response_model=List[CalendarItem])
def list_calendar():
    return list(DB["calendar"].values())

@app.post("/api/calendar", response_model=CalendarItem)
def create_calendar(item: CalendarCreate):
    cid = _id("cal")
    new_item = CalendarItem(id=cid, **item.model_dump())
    DB["calendar"][cid] = new_item
    return new_item

@app.delete("/api/calendar/{item_id}")
def delete_calendar(item_id: str):
    if item_id not in DB["calendar"]:
        raise HTTPException(status_code=404, detail="Calendar item not found")
    del DB["calendar"][item_id]
    return {"ok": True, "deleted": item_id}

@app.get("/api/queue", response_model=List[QueueItem])
def list_queue():
    return list(DB["queue"].values())

class QueueCreate(BaseModel):
    platform: Literal["youtube","shorts","tiktok","instagram"]
    clip_url: str
    caption: str

@app.post("/api/queue", response_model=QueueItem)
def create_queue(item: QueueCreate):
    qid = _id("q")
    qi = QueueItem(id=qid, **item.model_dump())
    DB["queue"][qid] = qi
    return qi

@app.post("/api/queue/{queue_id}/mark-posted", response_model=QueueItem)
def mark_posted(queue_id: str):
    if queue_id not in DB["queue"]:
        raise HTTPException(status_code=404, detail="Queue item not found")
    qi: QueueItem = DB["queue"][queue_id]
    qi.status = "posted"
    DB["queue"][queue_id] = qi
    return qi

@app.get("/api/analytics/summary", response_model=AnalyticsSummary)
def analytics_summary(period: Literal["7d","28d","90d"] = "28d"):
    totals = {"views": 18450, "likes": 1250, "comments": 138, "shares": 220}
    top_clips = [
        {"clip_id": "clip_abc123", "title": "Best Hook #1"},
        {"clip_id": "clip_def456", "title": "Before/After Results"},
    ]
    return AnalyticsSummary(period=period, totals=totals, top_clips=top_clips)
