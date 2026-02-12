from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# --- Auth ---
class LoginRequest(BaseModel):
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Peer ---
class PeerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = None
    speed_limit_mbps: Optional[float] = None
    monthly_quota_gb: Optional[float] = None
    notes: Optional[str] = None


class PeerUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    email: Optional[str] = None
    enabled: Optional[bool] = None
    speed_limit_mbps: Optional[float] = None
    monthly_quota_gb: Optional[float] = None
    notes: Optional[str] = None


class PeerResponse(BaseModel):
    id: int
    name: str
    email: Optional[str]
    public_key: str
    ip_address: str
    enabled: bool
    speed_limit_mbps: Optional[float]
    monthly_quota_gb: Optional[float]
    total_upload: int
    total_download: int
    current_month_upload: int
    current_month_download: int
    last_handshake: Optional[str]  # ISO format with timezone
    created_at: str  # ISO format with timezone
    updated_at: str  # ISO format with timezone
    notes: Optional[str]
    is_online: bool = False

    class Config:
        from_attributes = True


class PeerConfigResponse(BaseModel):
    config_text: str
    qr_svg: str


# --- Stats ---
class TrafficPoint(BaseModel):
    timestamp: str
    upload: int
    download: int


class DashboardStats(BaseModel):
    total_peers: int
    active_peers: int
    online_peers: int
    total_upload: int
    total_download: int
    current_month_upload: int
    current_month_download: int


class ServerStatus(BaseModel):
    interface: str
    public_key: str
    listening_port: int
    is_running: bool
    uptime: Optional[str] = None
