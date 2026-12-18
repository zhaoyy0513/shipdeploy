#!/usr/bin/env bash
# ShipDeploy worker — finish setup on the Google Cloud VM.
# Run over SSH AFTER shipdeploy.zip has been uploaded to the VM home directory
# (Compute Engine -> SSH in browser -> upload file), or after a git clone:
#   bash gcp-finish-setup.sh            # uses ~/shipdeploy.zip
#   REPO_URL=https://github.com/<user>/shipdeploy.git bash gcp-finish-setup.sh
set -euo pipefail

APP_DIR=/opt/shipdeploy
DATA_DIR=/var/lib/shipdeploy

# 1. Get the code -------------------------------------------------------------
if [ -n "${REPO_URL:-}" ]; then
  rm -rf "$APP_DIR/src"
  git clone "$REPO_URL" "$APP_DIR/src"
else
  rm -rf "$APP_DIR/src"
  mkdir -p "$APP_DIR/src"
  unzip -o "$HOME/shipdeploy.zip" -d "$APP_DIR/src"
  # zip may contain a top-level shipdeploy/ folder; flatten if so
  if [ -d "$APP_DIR/src/shipdeploy/worker" ]; then
    mv "$APP_DIR/src/shipdeploy/"* "$APP_DIR/src/" 2>/dev/null || true
    rmdir "$APP_DIR/src/shipdeploy" 2>/dev/null || true
  fi
fi
cd "$APP_DIR/src"

# 2. Python env + secrets ------------------------------------------------------
python3 -m venv .venv
.venv/bin/pip install --no-cache-dir -r requirements.txt

if [ ! -f .env ]; then cp .env.example .env 2>/dev/null || touch .env; fi
if ! grep -q '^WORKER_API_KEY=.\+' .env; then
  KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
  echo "WORKER_API_KEY=$KEY" >> .env
  echo "$KEY" > "$DATA_DIR/worker_api_key.txt"
  chmod 600 "$DATA_DIR/worker_api_key.txt"
  echo "Generated WORKER_API_KEY (also saved to $DATA_DIR/worker_api_key.txt): $KEY"
fi

# 3. Public HTTPS hostname via sslip.io (no domain purchase needed) -----------
EXT_IP=$(curl -s -H "Metadata-Flavor: Google" \
  http://metadata.google.internal/computeMetadata/v1/instance/network-interfaces/0/access-configs/0/external-ip)
HOST="$(echo "$EXT_IP" | tr '.' '-').sslip.io"
PUBLIC_BASE_URL="https://$HOST"
grep -v '^PUBLIC_BASE_URL=' .env > .env.tmp || true
echo "PUBLIC_BASE_URL=$PUBLIC_BASE_URL" >> .env.tmp
mv .env.tmp .env
echo "PUBLIC_BASE_URL=$PUBLIC_BASE_URL"

# 4. systemd service (worker on localhost only; Caddy faces the internet) -----
sudo tee /etc/systemd/system/shipdeploy-worker.service > /dev/null <<EOF
[Unit]
Description=ShipDeploy worker
After=network.target docker.service

[Service]
User=shipdeploy
WorkingDirectory=$APP_DIR/src/worker
ExecStart=$APP_DIR/src/.venv/bin/uvicorn worker:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=3
EnvironmentFile=$APP_DIR/src/.env
Environment=SHIPDEPLOY_DATA_DIR=$DATA_DIR

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/caddy/Caddyfile > /dev/null <<EOF
$HOST {
    reverse_proxy 127.0.0.1:8000
}
EOF

chown -R shipdeploy:shipdeploy "$APP_DIR" "$DATA_DIR"
sudo systemctl daemon-reload
sudo systemctl enable --now shipdeploy-worker
sudo systemctl restart caddy

# 5. Verify --------------------------------------------------------------------
sleep 3
curl -s http://127.0.0.1:8000/health || true
echo
echo "Next: open $PUBLIC_BASE_URL/health in a browser (first HTTPS cert may take ~1 min)."
echo "Then set DEPLOY_WORKER_URL=$PUBLIC_BASE_URL and WORKER_API_KEY in the Agentverse agent and restart it."
