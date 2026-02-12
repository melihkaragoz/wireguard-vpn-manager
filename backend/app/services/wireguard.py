import subprocess
import ipaddress
import os
import io
import base64
from typing import Optional
from datetime import datetime, timezone

import qrcode
import qrcode.image.svg
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Peer

settings = get_settings()


class WireGuardService:
    """Manages WireGuard operations: key generation, config writing, interface control."""

    @staticmethod
    def run_cmd(cmd: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, check=check)

    @staticmethod
    def generate_keypair() -> tuple[str, str]:
        private = WireGuardService.run_cmd("wg genkey").stdout.strip()
        public = WireGuardService.run_cmd(f"echo '{private}' | wg pubkey").stdout.strip()
        return private, public

    @staticmethod
    def generate_preshared_key() -> str:
        return WireGuardService.run_cmd("wg genpsk").stdout.strip()

    @staticmethod
    def get_server_public_key() -> str:
        config_path = f"{settings.WG_CONFIG_PATH}/{settings.WG_INTERFACE}.conf"
        try:
            result = WireGuardService.run_cmd(f"grep PrivateKey {config_path}")
            private_key = result.stdout.strip().split("=", 1)[1].strip()
            pub = WireGuardService.run_cmd(f"echo '{private_key}' | wg pubkey").stdout.strip()
            return pub
        except Exception:
            return ""

    @staticmethod
    def get_next_ip(db: Session) -> str:
        network = ipaddress.IPv4Network(settings.WG_SUBNET, strict=False)
        used_ips = set()
        used_ips.add(settings.WG_SERVER_IP)

        peers = db.query(Peer.ip_address).all()
        for p in peers:
            used_ips.add(p.ip_address)

        for host in network.hosts():
            ip_str = str(host)
            if ip_str not in used_ips:
                return ip_str

        raise ValueError("No available IP addresses in subnet")

    @staticmethod
    def write_server_config(db: Session):
        config_path = f"{settings.WG_CONFIG_PATH}/{settings.WG_INTERFACE}.conf"

        # Read current config to get server private key
        try:
            result = WireGuardService.run_cmd(f"grep PrivateKey {config_path}")
            server_private_key = result.stdout.strip().split("=", 1)[1].strip()
        except Exception:
            server_private_key, _ = WireGuardService.generate_keypair()

        iface = settings.WG_NETWORK_INTERFACE
        config = f"""[Interface]
Address = {settings.WG_SERVER_IP}/24
ListenPort = {settings.WG_PORT}
PrivateKey = {server_private_key}
PostUp = iptables -A FORWARD -i {settings.WG_INTERFACE} -j ACCEPT; iptables -t nat -A POSTROUTING -o {iface} -j MASQUERADE
PostDown = iptables -D FORWARD -i {settings.WG_INTERFACE} -j ACCEPT; iptables -t nat -D POSTROUTING -o {iface} -j MASQUERADE
"""

        peers = db.query(Peer).filter(Peer.enabled == True).all()
        for peer in peers:
            config += f"""
[Peer]
# {peer.name}
PublicKey = {peer.public_key}
AllowedIPs = {peer.ip_address}/32
"""
            if peer.preshared_key:
                config += f"PresharedKey = {peer.preshared_key}\n"

        with open(config_path, "w") as f:
            f.write(config)

        os.chmod(config_path, 0o600)

    @staticmethod
    def generate_client_config(peer: Peer) -> str:
        server_pubkey = WireGuardService.get_server_public_key()
        config = f"""[Interface]
PrivateKey = {peer.private_key}
Address = {peer.ip_address}/24
DNS = {settings.WG_DNS}

[Peer]
PublicKey = {server_pubkey}
Endpoint = {settings.WG_HOST}:{settings.WG_PORT}
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = {settings.WG_PERSISTENT_KEEPALIVE}
"""
        if peer.preshared_key:
            config += f"PresharedKey = {peer.preshared_key}\n"
        return config

    @staticmethod
    def generate_qr_svg(config_text: str) -> str:
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(config_text)
        qr.make(fit=True)
        factory = qrcode.image.svg.SvgPathImage
        img = qr.make_image(image_factory=factory)
        buffer = io.BytesIO()
        img.save(buffer)
        return buffer.getvalue().decode("utf-8")

    @staticmethod
    def sync_interface(db: Session):
        WireGuardService.write_server_config(db)
        iface = settings.WG_INTERFACE
        WireGuardService.run_cmd(f"wg-quick down {iface}", check=False)
        WireGuardService.run_cmd(f"wg-quick up {iface}", check=False)

    @staticmethod
    def add_peer_live(peer: Peer):
        iface = settings.WG_INTERFACE
        cmd = f"wg set {iface} peer {peer.public_key} allowed-ips {peer.ip_address}/32"
        if peer.preshared_key:
            # Write preshared key to temp file
            psk_path = f"/tmp/psk_{peer.id}"
            with open(psk_path, "w") as f:
                f.write(peer.preshared_key)
            cmd += f" preshared-key {psk_path}"
            WireGuardService.run_cmd(cmd, check=False)
            os.remove(psk_path)
        else:
            WireGuardService.run_cmd(cmd, check=False)

    @staticmethod
    def remove_peer_live(public_key: str):
        iface = settings.WG_INTERFACE
        WireGuardService.run_cmd(f"wg set {iface} peer {public_key} remove", check=False)

    @staticmethod
    def get_interface_stats() -> dict:
        iface = settings.WG_INTERFACE
        result = WireGuardService.run_cmd(f"wg show {iface} dump", check=False)
        if result.returncode != 0:
            return {"running": False, "peers": {}}

        lines = result.stdout.strip().split("\n")
        if not lines:
            return {"running": False, "peers": {}}

        # First line = interface info
        iface_parts = lines[0].split("\t")
        info = {
            "running": True,
            "public_key": iface_parts[1] if len(iface_parts) > 1 else "",
            "listening_port": int(iface_parts[2]) if len(iface_parts) > 2 else 0,
            "peers": {}
        }

        # Remaining lines = peers
        for line in lines[1:]:
            parts = line.split("\t")
            if len(parts) >= 8:
                pub_key = parts[0]
                info["peers"][pub_key] = {
                    "preshared_key": parts[1],
                    "endpoint": parts[2],
                    "allowed_ips": parts[3],
                    "latest_handshake": int(parts[4]) if parts[4] != "0" else 0,
                    "transfer_rx": int(parts[5]),  # download (from server perspective: received from peer)
                    "transfer_tx": int(parts[6]),  # upload (from server perspective: sent to peer)
                }

        return info

    @staticmethod
    def apply_speed_limit(peer: Peer):
        """Apply tc (traffic control) speed limit for a peer using their VPN IP."""
        ip = peer.ip_address
        iface = settings.WG_INTERFACE

        # Clear existing rules for this IP first
        WireGuardService.remove_speed_limit(peer)

        if peer.speed_limit_mbps and peer.speed_limit_mbps > 0:
            rate = f"{peer.speed_limit_mbps}mbit"
            burst = f"{max(int(peer.speed_limit_mbps * 1000 / 8), 15)}kb"

            # Ensure root qdisc exists
            WireGuardService.run_cmd(
                f"tc qdisc add dev {iface} root handle 1: htb default 999",
                check=False
            )
            # Default class (unlimited for unmatched traffic)
            WireGuardService.run_cmd(
                f"tc class add dev {iface} parent 1: classid 1:999 htb rate 1000mbit",
                check=False
            )

            # Create class for this peer using peer ID as class minor number
            class_id = f"1:{peer.id + 100}"
            WireGuardService.run_cmd(
                f"tc class add dev {iface} parent 1: classid {class_id} htb rate {rate} burst {burst}",
                check=False
            )
            # Filter to match traffic to this peer's IP
            WireGuardService.run_cmd(
                f"tc filter add dev {iface} parent 1: protocol ip prio 1 u32 match ip dst {ip}/32 flowid {class_id}",
                check=False
            )

    @staticmethod
    def remove_speed_limit(peer: Peer):
        """Remove tc rules for a peer."""
        iface = settings.WG_INTERFACE
        # We rebuild all rules when applying, so removing means we just skip this peer
        # For a targeted remove, we'd need to track filter handles
        pass

    @staticmethod
    def rebuild_all_speed_limits(db: Session):
        """Rebuild all tc rules from scratch."""
        iface = settings.WG_INTERFACE
        # Clear everything
        WireGuardService.run_cmd(f"tc qdisc del dev {iface} root", check=False)

        peers_with_limits = db.query(Peer).filter(
            Peer.enabled == True,
            Peer.speed_limit_mbps.isnot(None),
            Peer.speed_limit_mbps > 0
        ).all()

        if not peers_with_limits:
            return

        # Setup root qdisc
        WireGuardService.run_cmd(
            f"tc qdisc add dev {iface} root handle 1: htb default 999",
            check=False
        )
        WireGuardService.run_cmd(
            f"tc class add dev {iface} parent 1: classid 1:999 htb rate 1000mbit",
            check=False
        )

        for peer in peers_with_limits:
            rate = f"{peer.speed_limit_mbps}mbit"
            burst = f"{max(int(peer.speed_limit_mbps * 1000 / 8), 15)}kb"
            class_id = f"1:{peer.id + 100}"

            WireGuardService.run_cmd(
                f"tc class add dev {iface} parent 1: classid {class_id} htb rate {rate} burst {burst}",
                check=False
            )
            WireGuardService.run_cmd(
                f"tc filter add dev {iface} parent 1: protocol ip prio 1 u32 match ip dst {peer.ip_address}/32 flowid {class_id}",
                check=False
            )
