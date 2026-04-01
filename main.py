import os
import uuid
import threading
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Optional

from worker import run_video_job

# ─────────────────────────────────────────────
#  Job Store (in-memory)
# ─────────────────────────────────────────────
jobs: dict[str, dict] = {}
jobs_lock = threading.Lock()

app = FastAPI(
    title="AI Video Generator API",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
)


# ─────────────────────────────────────────────
#  Models
# ─────────────────────────────────────────────
class VideoRequest(BaseModel):
    prompt: str
    ratio: Optional[str] = "9:16"


# ─────────────────────────────────────────────
#  Job runner (background thread)
# ─────────────────────────────────────────────
def start_job(job_id: str, model: str, prompt: str, ratio: str):
    with jobs_lock:
        jobs[job_id] = {"status": "pending", "video_url": None, "error": None}

    def run():
        with jobs_lock:
            jobs[job_id]["status"] = "processing"

        result = run_video_job(model, prompt, ratio)

        with jobs_lock:
            if result.get("success"):
                jobs[job_id]["status"] = "done"
                jobs[job_id]["video_url"] = result["video_url"]
            else:
                jobs[job_id]["status"] = "failed"
                jobs[job_id]["error"] = result.get("error", "Unknown error")

    t = threading.Thread(target=run, daemon=True)
    t.start()


# ══════════════════════════════════════════════
#  GET /health  ← Railway Healthcheck endpoint
#  يجب أن يرد بـ 200 بسرعة بدون أي عمليات ثقيلة
# ══════════════════════════════════════════════
@app.get("/health")
def health_check():
    return {"status": "ok"}


# ─────────────────────────────────────────────
#  GET /  ← التوثيق JSON
# ─────────────────────────────────────────────
@app.get("/")
def root():
    base = os.getenv("RAILWAY_PUBLIC_DOMAIN", "https://your-app.up.railway.app")
    if not base.startswith("http"):
        base = f"https://{base}"

    return {
        "service": "AI Video Generator API",
        "version": "1.0.0",
        "description": "Generate AI videos using Veo or Seedance via veoaifree.com",
        "endpoints": {
            "POST /veo": {
                "description": "Generate video using Google Veo AI",
                "body": {"prompt": "string (required)", "ratio": "'9:16' | '16:9' (optional, default: '9:16')"},
                "example": {"prompt": "A dragon flying over mountains at sunset", "ratio": "16:9"},
                "curl": f'curl -X POST {base}/veo -H "Content-Type: application/json" -d \'{{"prompt":"A dragon flying","ratio":"16:9"}}\''
            },
            "POST /seedance": {
                "description": "Generate video using Seedance 2.0",
                "body": {"prompt": "string (required)", "ratio": "'9:16' | '16:9' (optional, default: '9:16')"},
                "example": {"prompt": "A cat dancing in the rain", "ratio": "9:16"},
                "curl": f'curl -X POST {base}/seedance -H "Content-Type: application/json" -d \'{{"prompt":"A cat dancing","ratio":"9:16"}}\''
            },
            "GET /status/{job_id}": {
                "description": "Poll for result. status values: pending | processing | done | failed",
                "done_response": {"job_id": "...", "status": "done", "video_url": "https://.../video.mp4", "error": None},
                "curl": f"curl {base}/status/YOUR_JOB_ID"
            },
            "GET /jobs": {
                "description": "List all jobs",
                "curl": f"curl {base}/jobs"
            },
            "GET /health": {
                "description": "Health check — returns {status: ok}",
                "curl": f"curl {base}/health"
            }
        },
        "workflow": [
            "1. POST /veo or /seedance → get job_id instantly",
            "2. Poll GET /status/{job_id} every 10-15 seconds",
            "3. When status == 'done' → video_url is ready",
            "4. If status == 'failed' → check error field"
        ],
        "notes": {
            "generation_time": "2-4 minutes per video",
            "ratio_options": ["9:16 (Portrait, default, faster)", "16:9 (Landscape)"],
            "polling_advice": "Poll every 10-15s. No need to poll faster."
        }
    }


# ─────────────────────────────────────────────
#  POST /veo
# ─────────────────────────────────────────────
@app.post("/veo")
def generate_veo(req: VideoRequest, background_tasks: BackgroundTasks):
    if not req.prompt.strip():
        raise HTTPException(400, "prompt cannot be empty")

    ratio = req.ratio if req.ratio in ("9:16", "16:9") else "9:16"
    job_id = str(uuid.uuid4())
    background_tasks.add_task(start_job, job_id, "veo", req.prompt.strip(), ratio)

    return {
        "job_id": job_id,
        "status": "pending",
        "model": "Google Veo AI",
        "ratio": ratio,
        "message": f"Job queued. Poll /status/{job_id} every 10-15s.",
        "poll_url": f"/status/{job_id}"
    }


# ─────────────────────────────────────────────
#  POST /seedance
# ─────────────────────────────────────────────
@app.post("/seedance")
def generate_seedance(req: VideoRequest, background_tasks: BackgroundTasks):
    if not req.prompt.strip():
        raise HTTPException(400, "prompt cannot be empty")

    ratio = req.ratio if req.ratio in ("9:16", "16:9") else "9:16"
    job_id = str(uuid.uuid4())
    background_tasks.add_task(start_job, job_id, "seedance", req.prompt.strip(), ratio)

    return {
        "job_id": job_id,
        "status": "pending",
        "model": "Seedance 2.0",
        "ratio": ratio,
        "message": f"Job queued. Poll /status/{job_id} every 10-15s.",
        "poll_url": f"/status/{job_id}"
    }


# ─────────────────────────────────────────────
#  GET /status/{job_id}
# ─────────────────────────────────────────────
@app.get("/status/{job_id}")
def get_status(job_id: str):
    with jobs_lock:
        job = jobs.get(job_id)

    if not job:
        raise HTTPException(404, f"Job '{job_id}' not found")

    return {
        "job_id": job_id,
        "status": job["status"],
        "video_url": job["video_url"],
        "error": job["error"]
    }


# ─────────────────────────────────────────────
#  GET /jobs
# ─────────────────────────────────────────────
@app.get("/jobs")
def list_jobs():
    with jobs_lock:
        return {
            "total": len(jobs),
            "jobs": {
                jid: {
                    "status": info["status"],
                    "has_video": info["video_url"] is not None,
                    "has_error": info["error"] is not None
                }
                for jid, info in jobs.items()
            }
        }
