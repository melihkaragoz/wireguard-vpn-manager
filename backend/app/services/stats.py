from datetime import datetime, timezone
import json
from sqlalchemy.orm import Session
from app.models import Peer, TrafficLog, ServerSettings
from app.services.wireguard import WireGuardService


class StatsService:
    """Collects and manages traffic statistics from WireGuard."""
    
    WG_COUNTERS_KEY = "wg_last_counters"

    @staticmethod
    def _get_last_counters(db: Session) -> dict:
        """Get last WG counter values from database."""
        setting = db.query(ServerSettings).filter(
            ServerSettings.key == StatsService.WG_COUNTERS_KEY
        ).first()
        if setting and setting.value:
            try:
                return json.loads(setting.value)
            except json.JSONDecodeError:
                return {}
        return {}

    @staticmethod
    def _save_last_counters(db: Session, counters: dict):
        """Save last WG counter values to database."""
        setting = db.query(ServerSettings).filter(
            ServerSettings.key == StatsService.WG_COUNTERS_KEY
        ).first()
        if not setting:
            setting = ServerSettings(key=StatsService.WG_COUNTERS_KEY)
            db.add(setting)
        setting.value = json.dumps(counters)

    @staticmethod
    def collect_stats(db: Session):
        """Poll WireGuard for current transfer stats and update database."""
        stats = WireGuardService.get_interface_stats()
        if not stats.get("running"):
            return

        peers = db.query(Peer).all()
        peer_map = {p.public_key: p for p in peers}
        
        # Load last known WG counters from DB
        last_counters = StatsService._get_last_counters(db)

        for pub_key, peer_stats in stats.get("peers", {}).items():
            peer = peer_map.get(pub_key)
            if not peer:
                continue

            # WireGuard reports cumulative transfer since interface start
            # tx from server = download for client, rx from server = upload for client
            new_download = peer_stats["transfer_tx"]  # server sent = client download
            new_upload = peer_stats["transfer_rx"]    # server received = client upload

            # Get last known values for this peer
            peer_counters = last_counters.get(pub_key, {})
            last_download = peer_counters.get("download", 0)
            last_upload = peer_counters.get("upload", 0)

            # Calculate delta
            if new_download > 0 or new_upload > 0:
                # Detect counter reset (WG interface restart - values are smaller than before)
                if new_download < last_download or new_upload < last_upload:
                    # Counter reset, treat current values as new delta
                    delta_download = new_download
                    delta_upload = new_upload
                else:
                    # Normal case - calculate difference
                    delta_download = new_download - last_download
                    delta_upload = new_upload - last_upload

                if delta_download > 0 or delta_upload > 0:
                    peer.total_download += delta_download
                    peer.total_upload += delta_upload
                    peer.current_month_download += delta_download
                    peer.current_month_upload += delta_upload

                    # Log traffic
                    log = TrafficLog(
                        peer_id=peer.id,
                        upload_bytes=delta_upload,
                        download_bytes=delta_download,
                    )
                    db.add(log)

            # Update handshake
            hs = peer_stats.get("latest_handshake", 0)
            if hs > 0:
                peer.last_handshake = datetime.fromtimestamp(hs, tz=timezone.utc)

            # Store current WG values for next delta calculation
            last_counters[pub_key] = {
                "download": new_download,
                "upload": new_upload,
            }

            # Check monthly quota
            if peer.monthly_quota_gb and peer.monthly_quota_gb > 0:
                total_month = peer.current_month_upload + peer.current_month_download
                quota_bytes = peer.monthly_quota_gb * 1024 * 1024 * 1024
                if total_month >= quota_bytes and peer.enabled:
                    peer.enabled = False
                    WireGuardService.remove_peer_live(peer.public_key)

        # Save counters to DB
        StatsService._save_last_counters(db, last_counters)
        db.commit()

    @staticmethod
    def reset_monthly_stats(db: Session):
        """Reset monthly counters - call on the 1st of each month."""
        db.query(Peer).update({
            Peer.current_month_upload: 0,
            Peer.current_month_download: 0,
        })
        # Re-enable peers that were disabled due to quota
        db.query(Peer).filter(
            Peer.enabled == False,
            Peer.monthly_quota_gb.isnot(None)
        ).update({Peer.enabled: True})
        db.commit()

    @staticmethod
    def get_traffic_history(db: Session, peer_id: int, period: str = "day") -> list[dict]:
        """Get traffic history for a peer grouped by time period."""
        from sqlalchemy import func, cast, Date
        from datetime import timedelta

        now = datetime.now(timezone.utc)

        if period == "hour":
            since = now - timedelta(hours=24)
            trunc = func.date_trunc('hour', TrafficLog.recorded_at)
        elif period == "day":
            since = now - timedelta(days=30)
            trunc = func.date_trunc('day', TrafficLog.recorded_at)
        elif period == "week":
            since = now - timedelta(weeks=12)
            trunc = func.date_trunc('week', TrafficLog.recorded_at)
        else:  # month
            since = now - timedelta(days=365)
            trunc = func.date_trunc('month', TrafficLog.recorded_at)

        query = db.query(
            trunc.label("period"),
            func.sum(TrafficLog.upload_bytes).label("upload"),
            func.sum(TrafficLog.download_bytes).label("download"),
        ).filter(
            TrafficLog.peer_id == peer_id,
            TrafficLog.recorded_at >= since,
        ).group_by("period").order_by("period")

        results = query.all()
        return [
            {
                "timestamp": r.period.isoformat() if r.period else "",
                "upload": r.upload or 0,
                "download": r.download or 0,
            }
            for r in results
        ]
