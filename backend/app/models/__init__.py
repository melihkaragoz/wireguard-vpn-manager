from sqlalchemy import Column, Integer, String, Boolean, DateTime, BigInteger, Float, Text
from sqlalchemy.sql import func
from app.database import Base


class Peer(Base):
    __tablename__ = "peers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, unique=True)
    email = Column(String(255), nullable=True)
    public_key = Column(String(255), nullable=False, unique=True)
    private_key = Column(String(255), nullable=False)
    preshared_key = Column(String(255), nullable=True)
    ip_address = Column(String(50), nullable=False, unique=True)
    enabled = Column(Boolean, default=True, nullable=False)

    # Bandwidth limits
    speed_limit_mbps = Column(Float, nullable=True)  # None = unlimited
    monthly_quota_gb = Column(Float, nullable=True)  # None = unlimited

    # Traffic stats
    total_upload = Column(BigInteger, default=0, nullable=False)
    total_download = Column(BigInteger, default=0, nullable=False)
    current_month_upload = Column(BigInteger, default=0, nullable=False)
    current_month_download = Column(BigInteger, default=0, nullable=False)

    # Metadata
    last_handshake = Column(DateTime, nullable=True)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    notes = Column(Text, nullable=True)


class TrafficLog(Base):
    __tablename__ = "traffic_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    peer_id = Column(Integer, nullable=False, index=True)
    upload_bytes = Column(BigInteger, default=0, nullable=False)
    download_bytes = Column(BigInteger, default=0, nullable=False)
    recorded_at = Column(DateTime, server_default=func.now(), nullable=False, index=True)


class ServerSettings(Base):
    __tablename__ = "server_settings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(Text, nullable=True)
