import os
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent / "worker"))
os.environ["SHIPDEPLOY_ALLOW_LOCAL"] = "1"

EXAMPLES = Path(__file__).parent.parent / "examples" / "hello-static"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SHIPDEPLOY_DATA_DIR", str(tmp_path / "data"))
    # Fresh module state per test so the engine uses the tmp data dir.
    for name in list(sys.modules):
        if name in ("worker", "deploy_engine"):
            del sys.modules[name]
    import worker

    return TestClient(worker.app)


def _wait_live(client, dep_id, timeout=30):
    deadline = time.time() + timeout
    dep = {}
    while time.time() < deadline:
        dep = client.get(f"/deployments/{dep_id}").json()
        if dep["status"] in ("live", "failed", "plan_ready"):
            return dep
        time.sleep(0.3)
    return dep


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["ok"] is True


def test_deploy_static_repo_end_to_end(client):
    resp = client.post("/deploy", json={"repo_url": str(EXAMPLES)})
    assert resp.status_code == 202
    dep_id = resp.json()["id"]
    dep = _wait_live(client, dep_id)
    assert dep["status"] == "live", dep
    assert dep["health"]["ok"] is True
    assert dep["live_url"].endswith(f"/apps/{dep_id}/")

    page = client.get(f"/apps/{dep_id}/")
    assert page.status_code == 200
    assert "Deployed by ShipDeploy" in page.text

    logs = client.get(f"/deployments/{dep_id}/logs").json()
    assert any("Health check: PASS" in line for line in logs["logs"])


def test_deploy_rejects_non_github_url(client):
    resp = client.post("/deploy", json={"repo_url": "https://gitlab.com/a/b"})
    assert resp.status_code == 400


def test_deploy_node_server_and_proxy(client, tmp_path):
    import shutil

    if shutil.which("node") is None or shutil.which("npm") is None:
        pytest.skip("node/npm not available")
    repo = tmp_path / "node-server-repo"
    repo.mkdir()
    (repo / "package.json").write_text(
        '{"name":"t","version":"1.0.0","scripts":{"start":"node server.js"}}'
    )
    (repo / "server.js").write_text(
        "const http = require('http');\n"
        "const port = process.env.PORT || 3000;\n"
        "http.createServer((req, res) => { res.end('node-server-ok ' + req.url); })"
        ".listen(port);\n"
    )
    resp = client.post("/deploy", json={"repo_url": str(repo)})
    assert resp.status_code == 202
    dep_id = resp.json()["id"]
    dep = _wait_live(client, dep_id, timeout=90)
    assert dep["status"] == "live", dep
    page = client.get(f"/apps/{dep_id}/")
    assert page.status_code == 200
    assert "node-server-ok" in page.text
    sub = client.get(f"/apps/{dep_id}/some/route")
    assert sub.status_code == 200
    assert "/some/route" in sub.text


def test_missing_deployment_404(client):
    assert client.get("/deployments/nope-000000").status_code == 404
    assert client.get("/apps/nope-000000/").status_code == 404


def test_public_base_url_derived_from_platform_env(monkeypatch):
    for name in list(sys.modules):
        if name in ("worker", "deploy_engine"):
            del sys.modules[name]
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "shipdeploy-worker.up.railway.app")
    import worker

    assert worker._public_base_url() == "https://shipdeploy-worker.up.railway.app"
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://deploy.example.com/")
    assert worker._public_base_url() == "https://deploy.example.com"


def test_live_server_cap_stops_oldest(tmp_path, monkeypatch):
    for name in list(sys.modules):
        if name in ("worker", "deploy_engine"):
            del sys.modules[name]
    monkeypatch.setenv("SHIPDEPLOY_DATA_DIR", str(tmp_path / "data"))
    import deploy_engine
    from deploy_engine import DeployEngine, Deployment

    monkeypatch.setattr(deploy_engine, "MAX_LIVE_SERVERS", 2)
    engine = DeployEngine(data_dir=tmp_path / "data")
    for i in range(3):
        dep = Deployment(id=f"old-{i}-aaaaaa", repo_url="https://github.com/a/b", owner="a", repo="b")
        dep.status = "live"
        dep.stack = {"kind": "node-server"}
        dep.created_at = f"2026-12-1{i}T00:00:00+00:00"
        engine.store.save(dep)
    static_dep = Deployment(id="static-aaaaaa", repo_url="https://github.com/a/c", owner="a", repo="c")
    static_dep.status = "live"
    static_dep.stack = {"kind": "static"}
    engine.store.save(static_dep)

    engine._enforce_live_server_cap("new-aaaaaa")

    # Cap is 2 live servers including the one about to start: the two
    # oldest servers are stopped, the newest and the static site stay live.
    assert engine.store.get("old-0-aaaaaa").status == "failed"
    assert engine.store.get("old-1-aaaaaa").status == "failed"
    assert engine.store.get("old-2-aaaaaa").status == "live"
    assert engine.store.get("static-aaaaaa").status == "live"
