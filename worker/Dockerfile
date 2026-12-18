FROM python:3.12-slim

# git + node are needed to clone and build user repositories.
RUN apt-get update \
 && apt-get install -y --no-install-recommends git curl ca-certificates \
 && curl -fsSL https://deb.nodesource.com/setup_22.x | bash - \
 && apt-get install -y --no-install-recommends nodejs \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY deploy_engine.py worker.py ./

# Ephemeral data dir by default: deployments are rebuilt on demand, so the
# worker works on hosts without a persistent volume (Railway trial, Render
# free). Mount a volume at /data and set SHIPDEPLOY_DATA_DIR=/data to keep
# deployment records across restarts.
ENV SHIPDEPLOY_DATA_DIR=/tmp/shipdeploy-data
# Keep npm builds inside small free-tier memory. Railway Trial caps each
# replica at 0.5 GB (Render free is also 512 MB), so the Node heap cap plus
# the Python worker must fit together; 320 MB heap + 2 resident servers
# leaves headroom instead of OOM-killing the whole worker.
ENV NODE_OPTIONS=--max-old-space-size=320
ENV SHIPDEPLOY_MAX_CONCURRENT_BUILDS=1
ENV SHIPDEPLOY_MAX_LIVE_SERVERS=2

# Railway and Render inject $PORT; local Docker runs default to 8000.
EXPOSE 8000

# NOTE: for Docker-based app deployments, run this container with the host
# Docker socket mounted (-v /var/run/docker.sock:/var/run/docker.sock) and
# install the docker CLI, or run the worker directly on a VM (see
# docs/AGENTVERSE_SETUP.md). On Railway/Render there is no Docker daemon,
# so Python/Dockerfile repos return a ready deployment package
# (plan_ready) while static and Node apps deploy live.
CMD ["sh", "-c", "uvicorn worker:app --host 0.0.0.0 --port ${PORT:-8000}"]
