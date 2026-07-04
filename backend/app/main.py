"""FastAPI uygulama giris noktasi.

Calistirmak icin:
    cd backend
    uvicorn app.main:app --reload
"""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import Settings, get_settings
from .hotelbeds import HotelbedsError
from .models import BookingRequest, CheckRateRequest, SearchRequest, SearchResponse
from .service import BookingService

app = FastAPI(
    title="Grup Otel Rezervasyon Sistemi",
    description="Hotelbeds (Apitude) tabanli, 10+ oda grup rezervasyon sistemi.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_service(settings: Settings = Depends(get_settings)) -> BookingService:
    return BookingService(settings)


@app.get("/api/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "status": "ok",
        "demo_mode": settings.demo_mode,
        "min_rooms": settings.min_rooms,
        "base_url": settings.hotelbeds_base_url,
    }


@app.get("/api/destinations")
async def destinations(
    q: str = "", service: BookingService = Depends(get_service)
) -> dict:
    try:
        return {"destinations": await service.search_destinations(q)}
    except HotelbedsError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/search", response_model=SearchResponse)
async def search(
    req: SearchRequest, service: BookingService = Depends(get_service)
) -> SearchResponse:
    try:
        return await service.search(req)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HotelbedsError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/checkrate")
async def check_rate(
    req: CheckRateRequest, service: BookingService = Depends(get_service)
) -> dict:
    try:
        return await service.check_rate(req.rate_key)
    except HotelbedsError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/book")
async def book(
    req: BookingRequest, service: BookingService = Depends(get_service)
) -> dict:
    try:
        return await service.book(req)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HotelbedsError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


# --- Frontend statik dosyalari -------------------------------------------
_FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
if _FRONTEND_DIR.is_dir():

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(_FRONTEND_DIR / "index.html")

    app.mount("/", StaticFiles(directory=_FRONTEND_DIR), name="frontend")
