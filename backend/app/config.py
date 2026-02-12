from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from zoneinfo import ZoneInfo


class Settings(BaseSettings):
    # App
    SECRET_KEY: str = "change-me-to-a-random-secret-key"
    ADMIN_PASSWORD: str = "admin"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    TIMEZONE: str = "UTC"
    
    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.TIMEZONE)

    # Database
    DB_USER: str = "wgmanager"
    DB_PASSWORD: str = "wgmanager_secret"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "wgmanager"

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # WireGuard
    WG_INTERFACE: str = "wg0"
    WG_HOST: str = "0.0.0.0"
    WG_PORT: int = 51820
    WG_SUBNET: str = "10.0.0.0/24"
    WG_SERVER_IP: str = "10.0.0.1"
    WG_DNS: str = "1.1.1.1,8.8.8.8"
    WG_CONFIG_PATH: str = "/etc/wireguard"
    WG_PERSISTENT_KEEPALIVE: int = 25
    WG_NETWORK_INTERFACE: str = "eth0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
