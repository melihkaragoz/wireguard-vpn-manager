from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime
import json

from app.database import SessionLocal, engine, Base
from app.routers import auth, peers, dashboard
from app.services.stats import StatsService
from app.services.wireguard import WireGuardService


class DateTimeEncoder(json.JSONEncoder):
    """JSON encoder that includes timezone info for datetime objects."""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

scheduler = BackgroundScheduler()


def collect_stats_job():
    db = SessionLocal()
    try:
        StatsService.collect_stats(db)
    finally:
        db.close()


def monthly_reset_job():
    db = SessionLocal()
    try:
        StatsService.reset_monthly_stats(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    scheduler.add_job(collect_stats_job, "interval", seconds=30, id="collect_stats")
    scheduler.add_job(monthly_reset_job, "cron", day=1, hour=0, minute=0, id="monthly_reset")
    scheduler.start()
    yield
    # Shutdown
    scheduler.shutdown()


app = FastAPI(
    title="WireGuard VPN Manager",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(peers.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "wireguard-vpn-manager"}
