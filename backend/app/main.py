from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import os
import torch

from app.config import settings
from app.api.routes_health import router as health_router
from app.api.routes_analysis import router as analysis_router
from app.api.routes_data import router as data_router
from app.api.routes_feedback import router as feedback_router
from app.api.routes_training import router as training_router
from app.db.database import engine
from app.db import models
from app.utils.path_security import resolve_confined_path

# Limit PyTorch CPU thread pools to 1 to drastically reduce container RAM footprint
torch.set_num_threads(1)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="POOTHAN Backend API",
    description="Backend foundation for POOTHAN - See Freshness. Predict Shelf Life.",
    version="0.2.0",
)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=()")
    return response


# CORS Setup
origins = [
    settings.frontend_origin,
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]
if settings.frontend_origin and settings.frontend_origin not in origins:
    origins.append(settings.frontend_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://.*\.vercel\.app|https://.*\.onrender\.com|https://.*\.hf\.space|http://localhost:\d+|http://127\.0\.0\.1:\d+",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Accept", "Authorization", "Content-Type", "X-Admin-Code"],
)

# Include routers
app.include_router(health_router)
app.include_router(analysis_router, prefix="/api/analyze", tags=["Analysis"])
app.include_router(data_router, prefix="/api/data", tags=["Data"])
app.include_router(feedback_router, prefix="/api/feedback", tags=["Feedback"])
app.include_router(training_router, prefix="/api/training", tags=["Training"])

# Optional all-in-one hosting: Mount frontend if dist exists
frontend_dist = Path(__file__).resolve().parent.parent.parent / "dist"
dist_index = frontend_dist / "index.html"

if frontend_dist.is_dir() and dist_index.is_file():
    assets_dir = frontend_dist / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api") or full_path.startswith("docs") or full_path == "openapi.json":
            return JSONResponse(status_code=404, content={"error": "Not Found"})

        if full_path:
            try:
                target = resolve_confined_path(frontend_dist, full_path, allow_leading_slash=True)
                if target.is_file():
                    return FileResponse(str(target))
            except ValueError:
                return JSONResponse(status_code=404, content={"error": "Not Found"})

        return FileResponse(str(dist_index))
else:
    @app.get("/")
    def read_root():
        return {"message": "Welcome to POOTHAN API. Go to /docs for Swagger UI or /api/health for health check."}
