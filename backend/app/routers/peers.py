from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session
from typing import List
from datetime import timezone

from app.database import get_db
from app.auth import get_current_user
from app.schemas import PeerCreate, PeerUpdate, PeerResponse, PeerConfigResponse
from app.models import Peer
from app.services.wireguard import WireGuardService
from app.config import get_settings

router = APIRouter(prefix="/api/peers", tags=["peers"], dependencies=[Depends(get_current_user)])


def convert_to_tz(dt, tz) -> str | None:
    """Convert naive or UTC datetime to target timezone ISO string with offset."""
    if dt is None:
        return None
    # If naive, assume UTC
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    # Convert to target timezone and return ISO format with offset
    return dt.astimezone(tz).isoformat()


def peer_to_response(peer: Peer, online_keys: set = None) -> PeerResponse:
    is_online = False
    if online_keys and peer.public_key in online_keys:
        is_online = True
    
    settings = get_settings()
    tz = settings.tz
    
    return PeerResponse(
        id=peer.id,
        name=peer.name,
        email=peer.email,
        public_key=peer.public_key,
        ip_address=peer.ip_address,
        enabled=peer.enabled,
        speed_limit_mbps=peer.speed_limit_mbps,
        monthly_quota_gb=peer.monthly_quota_gb,
        total_upload=peer.total_upload,
        total_download=peer.total_download,
        current_month_upload=peer.current_month_upload,
        current_month_download=peer.current_month_download,
        last_handshake=convert_to_tz(peer.last_handshake, tz),
        created_at=convert_to_tz(peer.created_at, tz),
        updated_at=convert_to_tz(peer.updated_at, tz),
        notes=peer.notes,
        is_online=is_online,
    )


def get_online_keys() -> set:
    stats = WireGuardService.get_interface_stats()
    online = set()
    import time
    now = time.time()
    for key, info in stats.get("peers", {}).items():
        hs = info.get("latest_handshake", 0)
        if hs > 0 and (now - hs) < 180:  # 3 minutes
            online.add(key)
    return online


@router.get("", response_model=List[PeerResponse])
def list_peers(db: Session = Depends(get_db)):
    peers = db.query(Peer).order_by(Peer.created_at.desc()).all()
    online_keys = get_online_keys()
    return [peer_to_response(p, online_keys) for p in peers]


@router.post("", response_model=PeerResponse, status_code=status.HTTP_201_CREATED)
def create_peer(data: PeerCreate, db: Session = Depends(get_db)):
    # Check name uniqueness
    existing = db.query(Peer).filter(Peer.name == data.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Peer name already exists")

    # Generate keys
    private_key, public_key = WireGuardService.generate_keypair()
    preshared_key = WireGuardService.generate_preshared_key()

    # Get next available IP
    ip_address = WireGuardService.get_next_ip(db)

    peer = Peer(
        name=data.name,
        email=data.email,
        public_key=public_key,
        private_key=private_key,
        preshared_key=preshared_key,
        ip_address=ip_address,
        speed_limit_mbps=data.speed_limit_mbps,
        monthly_quota_gb=data.monthly_quota_gb,
        notes=data.notes,
    )
    db.add(peer)
    db.commit()
    db.refresh(peer)

    # Update WireGuard config and add peer live
    WireGuardService.write_server_config(db)
    WireGuardService.add_peer_live(peer)

    # Apply speed limit if set
    if peer.speed_limit_mbps:
        WireGuardService.rebuild_all_speed_limits(db)

    return peer_to_response(peer)


@router.get("/{peer_id}", response_model=PeerResponse)
def get_peer(peer_id: int, db: Session = Depends(get_db)):
    peer = db.query(Peer).filter(Peer.id == peer_id).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found")
    online_keys = get_online_keys()
    return peer_to_response(peer, online_keys)


@router.patch("/{peer_id}", response_model=PeerResponse)
def update_peer(peer_id: int, data: PeerUpdate, db: Session = Depends(get_db)):
    peer = db.query(Peer).filter(Peer.id == peer_id).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found")

    update_data = data.model_dump(exclude_unset=True)
    was_enabled = peer.enabled
    speed_changed = False

    for key, value in update_data.items():
        if key == "speed_limit_mbps" and getattr(peer, key) != value:
            speed_changed = True
        setattr(peer, key, value)

    db.commit()
    db.refresh(peer)

    # If enabled status changed, update WireGuard
    if "enabled" in update_data:
        if peer.enabled and not was_enabled:
            WireGuardService.write_server_config(db)
            WireGuardService.add_peer_live(peer)
        elif not peer.enabled and was_enabled:
            WireGuardService.write_server_config(db)
            WireGuardService.remove_peer_live(peer.public_key)

    # If speed limit changed, rebuild tc rules
    if speed_changed:
        WireGuardService.rebuild_all_speed_limits(db)

    return peer_to_response(peer)


@router.delete("/{peer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_peer(peer_id: int, db: Session = Depends(get_db)):
    peer = db.query(Peer).filter(Peer.id == peer_id).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found")

    public_key = peer.public_key

    # Remove from DB
    db.delete(peer)
    db.commit()

    # Remove from WireGuard
    WireGuardService.remove_peer_live(public_key)
    WireGuardService.write_server_config(db)
    WireGuardService.rebuild_all_speed_limits(db)


@router.get("/{peer_id}/config", response_model=PeerConfigResponse)
def get_peer_config(peer_id: int, db: Session = Depends(get_db)):
    peer = db.query(Peer).filter(Peer.id == peer_id).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found")

    config_text = WireGuardService.generate_client_config(peer)
    qr_svg = WireGuardService.generate_qr_svg(config_text)

    return PeerConfigResponse(config_text=config_text, qr_svg=qr_svg)


@router.post("/{peer_id}/toggle", response_model=PeerResponse)
def toggle_peer(peer_id: int, db: Session = Depends(get_db)):
    peer = db.query(Peer).filter(Peer.id == peer_id).first()
    if not peer:
        raise HTTPException(status_code=404, detail="Peer not found")

    peer.enabled = not peer.enabled
    db.commit()
    db.refresh(peer)

    if peer.enabled:
        WireGuardService.write_server_config(db)
        WireGuardService.add_peer_live(peer)
    else:
        WireGuardService.write_server_config(db)
        WireGuardService.remove_peer_live(peer.public_key)

    return peer_to_response(peer)
