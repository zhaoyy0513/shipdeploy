#!/usr/bin/env bash
# ShipDeploy worker — Google Cloud VM startup script (runs as root on first boot).
# Paste into: Create VM -> Advanced options -> Management -> Startup script.
# It only installs the base environment. Code transfer + service start is in
# gcp-finish-setup.sh, run once over SSH after shipdeploy.zip is on the VM.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y --no-install-recommends \
  git curl unzip ca-certificates gnupg \
  python3 python3-venv python3-pip \
  docker.io

# Node.js 20 (worker builds Node user apps)
curl -fsSL https://deb.nodesource.com/setup_20.x | bash -
apt-get install -y --no-install-recommends nodejs

# Caddy (automatic HTTPS reverse proxy in front of the worker on :8000)
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' \
  | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' \
  | tee /etc/apt/sources.list.d/caddy-stable.list
apt-get update
apt-get install -y caddy

systemctl enable --now docker
systemctl enable caddy || true

# Dedicated unprivileged user + app directory
id shipdeploy >/dev/null 2>&1 || useradd --system --create-home --shell /bin/bash shipdeploy
usermod -aG docker shipdeploy
mkdir -p /opt/shipdeploy /var/lib/shipdeploy
chown -R shipdeploy:shipdeploy /opt/shipdeploy /var/lib/shipdeploy

echo "shipdeploy base environment ready $(date -Is)" > /var/lib/shipdeploy/startup-done.txt
