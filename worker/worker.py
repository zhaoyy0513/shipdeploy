"""ShipDeploy worker: the Linux computer that actually deploys apps.

Run it on your Luxor VM (or any Linux host / your laptop for development):

    uvicorn worker:app --host 0.0.0.0 --port 8000

Environment:
    PUBLIC_BASE_URL     Public URL of this worker, used to build live URLs
                        (e.g. https://deploy.example.com). Defaults to
                        http://localhost:8000 for local development.
    WORKER_API_KEY      If set, POST /deploy and redeploy require this key in
                        the X-API-Key header. The ShipDeploy agent holds the
                        key; judges never see it. Set it in production.
    SHIPDEPLOY_DATA_DIR Where clones, sites and deployment records live.

Deployed apps are served at {PUBLIC_BASE_URL}/apps/<deployment-id>/ .
"""

from __future__ import annotations

import os
import threading

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

from deploy_engine import DeployEngine, parse_github_url

def _public_base_url() -> str:
    """Public URL of this worker, used to build live URLs for deployments.

    Explicit PUBLIC_BASE_URL wins. On Railway / Render the platform injects
    the public domain, so derive it there and nobody has to paste the URL
    back into the service after the first deploy.
    """
    explicit = os.getenv("PUBLIC_BASE_URL", "").strip()
    if explicit:
        return explicit.rstrip("/")
    railway_domain = os.getenv("RAILWAY_PUBLIC_DOMAIN", "").strip()
    if railway_domain:
        return f"https://{railway_domain}".rstrip("/")
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").strip()
    if render_url:
        return render_url.rstrip("/")
    return "http://localhost:8000"


PUBLIC_BASE_URL = _public_base_url()
WORKER_API_KEY = os.getenv("WORKER_API_KEY", "")

engine = DeployEngine()
app = FastAPI(title="ShipDeploy Worker", version="0.1.0")


class DeployRequest(BaseModel):
    repo_url: str


def _require_key(x_api_key: str = Header(default="")) -> None:
    if WORKER_API_KEY and x_api_key != WORKER_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


def _run_deploy(deployment_id: str) -> None:
    dep = engine.store.get(deployment_id)
    if dep is not None:
        engine.deploy(dep)


@app.get("/health")
def health() -> dict:
    return {
        "ok": True,
        "service": "shipdeploy-worker",
        "deployments": engine.store.count(),
        "public_base_url": PUBLIC_BASE_URL,
    }


@app.post("/deploy")
def deploy(req: DeployRequest, x_api_key: str = Header(default="")) -> JSONResponse:
    _require_key(x_api_key)
    try:
        dep = engine.create_deployment(req.repo_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if dep.status in ("cloning", "building"):
        return JSONResponse(dep.public_dict(PUBLIC_BASE_URL), status_code=202)
    dep.status = "queued"
    engine.store.save(dep)
    threading.Thread(target=_run_deploy, args=(dep.id,), daemon=True).start()
    return JSONResponse(dep.public_dict(PUBLIC_BASE_URL), status_code=202)


@app.get("/deployments")
def list_deployments() -> list:
    return [d.public_dict(PUBLIC_BASE_URL) for d in engine.store.list()]


@app.get("/deployments/{deployment_id}")
def get_deployment(deployment_id: str) -> dict:
    dep = engine.store.get(deployment_id)
    if dep is None:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return dep.public_dict(PUBLIC_BASE_URL)


@app.get("/deployments/{deployment_id}/logs")
def get_logs(deployment_id: str, tail: int = 80) -> dict:
    dep = engine.store.get(deployment_id)
    if dep is None:
        raise HTTPException(status_code=404, detail="Deployment not found")
    tail = max(1, min(tail, 300))
    return {"id": dep.id, "status": dep.status, "logs": dep.logs[-tail:]}


@app.post("/deployments/{deployment_id}/redeploy")
def redeploy(deployment_id: str, x_api_key: str = Header(default="")) -> JSONResponse:
    _require_key(x_api_key)
    dep = engine.store.get(deployment_id)
    if dep is None:
        raise HTTPException(status_code=404, detail="Deployment not found")
    if dep.status in ("cloning", "building"):
        return JSONResponse(dep.public_dict(PUBLIC_BASE_URL), status_code=202)
    dep.status = "queued"
    engine.store.save(dep)
    threading.Thread(target=_run_deploy, args=(dep.id,), daemon=True).start()
    return JSONResponse(dep.public_dict(PUBLIC_BASE_URL), status_code=202)


@app.api_route("/apps/{deployment_id}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
async def serve_app(deployment_id: str, path: str, request: Request):
    dep = engine.store.get(deployment_id)
    if dep is None or dep.status != "live":
        raise HTTPException(status_code=404, detail="App not found or not live")
    kind = dep.stack.get("kind")
    if kind in ("static", "node-static"):
        file_path = engine.static_file(dep, path)
        if file_path is None:
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(file_path)
    if dep.port:
        return await _proxy(dep.port, path, request)
    raise HTTPException(status_code=404, detail="App has no live runtime")


async def _proxy(port: int, path: str, request: Request) -> Response:
    url = f"http://127.0.0.1:{port}/{path}"
    if request.url.query:
        url = f"{url}?{request.url.query}"
    headers = {k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")}
    body = await request.body()
    # trust_env=False: the upstream is always 127.0.0.1, so HTTP_PROXY-style
    # environment settings must never reroute (or break) this local proxy hop.
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=False, trust_env=False) as client:
        try:
            upstream = await client.request(request.method, url, headers=headers, content=body)
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="App server is not answering")
    response_headers = {
        k: v
        for k, v in upstream.headers.items()
        if k.lower() not in ("content-length", "content-encoding", "transfer-encoding", "connection")
    }
    return Response(content=upstream.content, status_code=upstream.status_code, headers=response_headers)


@app.get("/")
def root() -> dict:
    return {
        "service": "ShipDeploy Worker",
        "docs": "/docs",
        "health": "/health",
        "deployed_apps": "/apps/<deployment-id>/",
        "note": "Deployments are created by the ShipDeploy ASI:One agent via POST /deploy.",
    }
