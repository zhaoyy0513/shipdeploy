"""HTTP client the ShipDeploy agent uses to talk to the deploy worker."""

from __future__ import annotations

import asyncio
import os

import httpx

WORKER_URL = os.getenv("DEPLOY_WORKER_URL", "http://localhost:8000").rstrip("/")
WORKER_API_KEY = os.getenv("WORKER_API_KEY", "")
POLL_INTERVAL_S = float(os.getenv("SHIPDEPLOY_POLL_INTERVAL_S", "4"))
# Small free hosts build slowly; 15 minutes covers a cold start plus a
# slow npm install/build without abandoning a deployment mid-flight.
POLL_TIMEOUT_S = float(os.getenv("SHIPDEPLOY_POLL_TIMEOUT_S", "900"))


class WorkerError(Exception):
    pass


def _headers() -> dict:
    return {"X-API-Key": WORKER_API_KEY} if WORKER_API_KEY else {}


class _TransientWorkerError(WorkerError):
    """Worker unreachable or gateway error: worth waking and retrying."""


async def _request(method: str, path: str, timeout: float = 30.0, **kwargs) -> dict:
    url = f"{WORKER_URL}{path}"
    try:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.request(method, url, headers=_headers(), **kwargs)
        except httpx.InvalidURL:
            # Some environments export proxy variables httpx cannot parse
            # (e.g. IPv6 NO_PROXY entries). The worker URL is explicit
            # configuration, so retrying without env proxies is safe.
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                resp = await client.request(method, url, headers=_headers(), **kwargs)
    except httpx.HTTPError as exc:
        raise _TransientWorkerError(f"Could not reach the deploy worker at {WORKER_URL}: {exc}") from exc
    if resp.status_code in (502, 503, 504):
        raise _TransientWorkerError(f"Deploy worker gateway returned {resp.status_code}")
    if resp.status_code >= 400:
        detail = ""
        try:
            detail = resp.json().get("detail", "")
        except Exception:
            detail = resp.text[:300]
        raise WorkerError(f"Deploy worker returned {resp.status_code}: {detail}")
    return resp.json()


async def wake_worker() -> bool:
    """Wait for a sleeping free-tier worker (Render/Railway) to come up."""
    for timeout in (70.0, 70.0, 30.0):
        try:
            await _request("GET", "/health", timeout=timeout)
            return True
        except Exception:
            await asyncio.sleep(5)
    return False


async def _request_resilient(method: str, path: str, **kwargs) -> dict:
    try:
        return await _request(method, path, **kwargs)
    except _TransientWorkerError:
        await wake_worker()
        return await _request(method, path, **kwargs)


async def start_deploy(repo_url: str) -> dict:
    return await _request_resilient("POST", "/deploy", json={"repo_url": repo_url})


async def get_deployment(deployment_id: str) -> dict:
    return await _request_resilient("GET", f"/deployments/{deployment_id}")


async def get_logs(deployment_id: str, tail: int = 60) -> dict:
    return await _request_resilient("GET", f"/deployments/{deployment_id}/logs", params={"tail": tail})


async def redeploy(deployment_id: str) -> dict:
    return await _request_resilient("POST", f"/deployments/{deployment_id}/redeploy")


async def wait_for_deployment(deployment_id: str) -> dict:
    """Poll until the deployment reaches a terminal state or we time out."""
    waited = 0.0
    dep = await get_deployment(deployment_id)
    while dep.get("status") in ("queued", "cloning", "building") and waited < POLL_TIMEOUT_S:
        await asyncio.sleep(POLL_INTERVAL_S)
        waited += POLL_INTERVAL_S
        try:
            dep = await _request("GET", f"/deployments/{deployment_id}")
        except Exception:
            continue  # transient poll failure: keep waiting, don't abandon the build
    return dep
