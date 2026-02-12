# WireGuard VPN Manager

A self-hosted web application to manage your WireGuard VPN server. Add, remove, and configure peers with a clean dashboard — no SSH required.

## Features

- **Peer Management** — Add, edit, delete, enable/disable peers from the UI
- **QR Code Generation** — Scan configs directly on mobile devices
- **Traffic Monitoring** — Real-time upload/download stats per peer
- **Bandwidth Control** — Per-peer speed limits (Mbps) and monthly quotas (GB)
- **Traffic Charts** — Hourly, daily, weekly, and monthly traffic visualization
- **Auto Stats Collection** — Traffic data collected every 30 seconds
- **Monthly Quota Reset** — Automatic reset on the 1st of each month
- **Dark Theme** — Clean, modern UI built with React + shadcn/ui

## Prerequisites

- Ubuntu server with WireGuard already installed and configured
- Docker and Docker Compose installed
- Root access

## Quick Start

1. **Clone the repository:**
```bash
git clone https://github.com/Skyloop-Cloud/wireguard-vpn-manager.git
cd wireguard-vpn-manager
```

2. **Create `.env` file:**
```bash
cp .env.example .env
nano .env
```

Edit the following values:
- `ADMIN_PASSWORD` — Your login password
- `SECRET_KEY` — Random string for JWT signing
- `WG_HOST` — Your server's public IP
- `WG_NETWORK_INTERFACE` — Your server's network interface (usually `eth0`)

3. **Start the application:**
```bash
docker compose up -d --build
```

4. **Access the dashboard:**
- API: `http://YOUR_SERVER_IP:4042`
- UI: `http://YOUR_SERVER_IP:4043`

5. **Open firewall ports (if using UFW):**
```bash
ufw allow 4042/tcp
ufw allow 4043/tcp
```

## Architecture

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Frontend   │────▶│   Backend    │────▶│  PostgreSQL   │
│  React/Nginx │     │   FastAPI    │     │              │
│   :4043      │     │   :4042      │     │   :5432      │
└──────────────┘     └──────┬───────┘     └──────────────┘
                            │
                     ┌──────▼───────┐
                     │  WireGuard   │
                     │  Interface   │
                     │   :51820     │
                     └──────────────┘
```

- **Backend** runs with `network_mode: host` to access WireGuard interface directly
- **Frontend** runs in a container, proxies API requests to backend via nginx
- **Database** runs in a container with data persisted in a Docker volume

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_PORT` | `4043` | Frontend port |
| `SECRET_KEY` | `change-me...` | JWT signing key |
| `ADMIN_PASSWORD` | `admin` | Dashboard login password |
| `DB_USER` | `wgmanager` | PostgreSQL username |
| `DB_PASSWORD` | `wgmanager_secret` | PostgreSQL password |
| `DB_NAME` | `wgmanager` | Database name |
| `DB_HOST` | `localhost` | Database host |
| `DB_PORT` | `5432` | Database port |
| `WG_INTERFACE` | `wg0` | WireGuard interface name |
| `WG_HOST` | `0.0.0.0` | Server public IP for client configs |
| `WG_PORT` | `51820` | WireGuard listening port |
| `WG_SUBNET` | `10.0.0.0/24` | VPN subnet |
| `WG_SERVER_IP` | `10.0.0.1` | Server VPN IP |
| `WG_DNS` | `1.1.1.1,8.8.8.8` | DNS servers for clients |
| `WG_CONFIG_PATH` | `/etc/wireguard` | WireGuard config directory |
| `WG_PERSISTENT_KEEPALIVE` | `25` | Keepalive interval for clients |
| `WG_NETWORK_INTERFACE` | `eth0` | Server network interface for NAT |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/login` | Login and get JWT token |
| GET | `/api/dashboard` | Dashboard statistics |
| GET | `/api/server/status` | WireGuard server status |
| GET | `/api/peers` | List all peers |
| POST | `/api/peers` | Create new peer |
| GET | `/api/peers/:id` | Get peer details |
| PATCH | `/api/peers/:id` | Update peer |
| DELETE | `/api/peers/:id` | Delete peer |
| POST | `/api/peers/:id/toggle` | Enable/disable peer |
| GET | `/api/peers/:id/config` | Get client config + QR code |
| GET | `/api/peers/:id/traffic` | Peer traffic history |
| GET | `/api/traffic/global` | Global traffic history |

## License

MIT
