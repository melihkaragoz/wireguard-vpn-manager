from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.auth import get_current_user
from app.schemas import DashboardStats, ServerStatus, TrafficPoint
from app.models import Peer
from app.services.wireguard import WireGuardService
from app.services.stats import StatsService

router = APIRouter(prefix="/api", tags=["dashboard"], dependencies=[Depends(get_current_user)])


@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard(db: Session = Depends(get_db)):
    total = db.query(func.count(Peer.id)).scalar() or 0
    active = db.query(func.count(Peer.id)).filter(Peer.enabled == True).scalar() or 0

    stats = WireGuardService.get_interface_stats()
    import time
    now = time.time()
    online = 0
    for key, info in stats.get("peers", {}).items():
        hs = info.get("latest_handshake", 0)
        if hs > 0 and (now - hs) < 180:
            online += 1

    totals = db.query(
        func.sum(Peer.total_upload),
        func.sum(Peer.total_download),
        func.sum(Peer.current_month_upload),
        func.sum(Peer.current_month_download),
    ).first()

    return DashboardStats(
        total_peers=total,
        active_peers=active,
        online_peers=online,
        total_upload=totals[0] or 0,
        total_download=totals[1] or 0,
        current_month_upload=totals[2] or 0,
        current_month_download=totals[3] or 0,
    )


@router.get("/server/status", response_model=ServerStatus)
def get_server_status():
    stats = WireGuardService.get_interface_stats()
    from app.config import get_settings
    settings = get_settings()

    return ServerStatus(
        interface=settings.WG_INTERFACE,
        public_key=stats.get("public_key", ""),
        listening_port=stats.get("listening_port", 0),
        is_running=stats.get("running", False),
    )


@router.get("/peers/{peer_id}/traffic")
def get_peer_traffic(
    peer_id: int,
    period: str = Query("day", regex="^(hour|day|week|month)$"),
    db: Session = Depends(get_db),
):
    return StatsService.get_traffic_history(db, peer_id, period)


@router.get("/traffic/global")
def get_global_traffic(
    period: str = Query("day", regex="^(hour|day|week|month)$"),
    db: Session = Depends(get_db),
):
    from sqlalchemy import func as sqlfunc
    from app.models import TrafficLog
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    if period == "hour":
        since = now - timedelta(hours=24)
        trunc = sqlfunc.date_trunc('hour', TrafficLog.recorded_at)
    elif period == "day":
        since = now - timedelta(days=30)
        trunc = sqlfunc.date_trunc('day', TrafficLog.recorded_at)
    elif period == "week":
        since = now - timedelta(weeks=12)
        trunc = sqlfunc.date_trunc('week', TrafficLog.recorded_at)
    else:
        since = now - timedelta(days=365)
        trunc = sqlfunc.date_trunc('month', TrafficLog.recorded_at)

    results = db.query(
        trunc.label("period"),
        sqlfunc.sum(TrafficLog.upload_bytes).label("upload"),
        sqlfunc.sum(TrafficLog.download_bytes).label("download"),
    ).filter(
        TrafficLog.recorded_at >= since
    ).group_by("period").order_by("period").all()

    return [
        {"timestamp": r.period.isoformat(), "upload": r.upload or 0, "download": r.download or 0}
        for r in results
    ]
