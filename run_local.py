#!/usr/bin/env python3
"""One-command local ShipDeploy worker + public tunnel (no cloud account, no card).

Usage:
    python run_local.py            # worker + Cloudflare quick tunnel + self-test
    python run_local.py --no-tunnel  # worker only (local testing)

What it does:
1. Creates .venv and installs the worker dependencies (first run only).
2. Generates a worker API key (saved to .shipdeploy-local.json, git-ignored).
3. Starts the deploy worker on port 8000.
4. Downloads cloudflared if needed and opens a public HTTPS tunnel.
5. Restarts the worker with the public URL, runs a real self-test deployment
   of a public GitHub repo, and prints the exact values to paste into the
   Agentverse hosted agent (DEPLOY_WORKER_URL + WORKER_API_KEY).

Keep this window open while judges test the agent: the tunnel URL stays the
same as long as this process runs. Press Ctrl+C to stop everything.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / ".shipdeploy-local.json"
PORT = 8000
LOCAL_URL = f"http://localhost:{PORT}"
SELF_TEST_REPO = "https://github.com/mdn/beginner-html-site-styled"


def log(msg: str) -> None:
    print(f"[shipdeploy] {msg}", flush=True)


def venv_python() -> Path:
    venv = ROOT / ".venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        log("Creating .venv and installing worker dependencies (first run)...")
        subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
        subprocess.run(
            [str(py), "-m", "pip", "install", "-q", "-r", str(ROOT / "worker" / "requirements.txt")],
            check=True,
        )
    return py


def load_or_create_key() -> str:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())["worker_api_key"]
        except Exception:
            pass
    key = secrets.token_urlsafe(24)
    STATE_FILE.write_text(json.dumps({"worker_api_key": key}, indent=2))
    log(f"Generated worker API key, saved to {STATE_FILE.name} (do not commit it).")
    return key


def start_worker(py: Path, public_url: str, api_key: str) -> subprocess.Popen:
    env = {
        **os.environ,
        "PUBLIC_BASE_URL": public_url,
        "WORKER_API_KEY": api_key,
        "SHIPDEPLOY_DATA_DIR": str(ROOT / "worker" / "data"),
    }
    proc = subprocess.Popen(
        [str(py), "-m", "uvicorn", "worker:app", "--host", "127.0.0.1", "--port", str(PORT)],
        cwd=ROOT / "worker",
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"{LOCAL_URL}/health", timeout=2) as resp:
                if resp.status == 200:
                    log(f"Worker is up (public base: {public_url})")
                    return proc
        except Exception:
            if proc.poll() is not None:
                raise RuntimeError("Worker exited during startup; see output above.")
            time.sleep(0.5)
    raise RuntimeError("Worker did not become healthy in time.")


def cloudflared_path() -> Path:
    found = shutil.which("cloudflared")
    if found:
        return Path(found)
    name = "cloudflared.exe" if os.name == "nt" else "cloudflared"
    local = ROOT / name
    if local.exists():
        return local
    system, machine = platform.system().lower(), platform.machine().lower()
    if system == "windows":
        asset = "cloudflared-windows-amd64.exe"
    elif system == "darwin":
        asset = "cloudflared-darwin-arm64.tgz" if machine == "arm64" else "cloudflared-darwin-amd64.tgz"
    else:
        asset = "cloudflared-linux-arm64" if machine in ("arm64", "aarch64") else "cloudflared-linux-amd64"
    url = f"https://github.com/cloudflare/cloudflared/releases/latest/download/{asset}"
    log(f"Downloading cloudflared from {url} ...")
    download = ROOT / asset
    urllib.request.urlretrieve(url, download)
    if asset.endswith(".tgz"):
        import tarfile

        with tarfile.open(download) as tf:
            tf.extractall(ROOT)
        download.unlink()
    else:
        download.rename(local)
    if os.name != "nt":
        local.chmod(0o755)
    return local


def start_tunnel() -> tuple[subprocess.Popen, str]:
    cf = cloudflared_path()
    proc = subprocess.Popen(
        [str(cf), "tunnel", "--url", LOCAL_URL, "--no-autoupdate"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    pattern = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
    deadline = time.time() + 60
    while time.time() < deadline:
        line = proc.stdout.readline() if proc.stdout else ""
        if not line and proc.poll() is not None:
            break
        match = pattern.search(line or "")
        if match:
            url = match.group(0)
            # cloudflared also logs its API endpoint (api.trycloudflare.com)
            # before the real tunnel hostname appears; never use that one.
            if url == "https://api.trycloudflare.com":
                continue
            log(f"Public tunnel URL: {url}")
            return proc, url
    proc.terminate()
    raise RuntimeError("Could not open a Cloudflare quick tunnel (network blocked?). Try --no-tunnel for local testing.")


def self_test(api_key: str) -> None:
    log(f"Self-test: deploying {SELF_TEST_REPO} ...")
    req = urllib.request.Request(
        f"{LOCAL_URL}/deploy",
        data=json.dumps({"repo_url": SELF_TEST_REPO}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        dep = json.loads(resp.read())
    dep_id = dep["id"]
    for _ in range(120):
        with urllib.request.urlopen(f"{LOCAL_URL}/deployments/{dep_id}", timeout=10) as resp:
            dep = json.loads(resp.read())
        if dep["status"] in ("live", "failed"):
            break
        time.sleep(3)
    if dep["status"] != "live":
        raise RuntimeError(f"Self-test deployment failed: {dep.get('error') or dep['status']}")
    live_url = dep["live_url"]
    with urllib.request.urlopen(live_url.replace("http://localhost", "http://127.0.0.1"), timeout=15) as resp:
        html = resp.read().decode("utf-8", "ignore")
    assert "Mozilla is cool" in html, "Live page content check failed"
    log(f"Self-test PASS. Live URL: {live_url}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-tunnel", action="store_true", help="run the worker locally without a public tunnel")
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        log("Python 3.10+ is required.")
        return 1
    if shutil.which("node") is None:
        log("Note: Node.js not found. Static sites will deploy; Node apps need Node installed.")

    py = venv_python()
    api_key = load_or_create_key()
    worker = start_worker(py, LOCAL_URL, api_key)
    tunnel = None
    public_url = LOCAL_URL
    try:
        if not args.no_tunnel:
            tunnel, public_url = start_tunnel()
            worker.terminate()
            worker.wait(timeout=10)
            worker = start_worker(py, public_url, api_key)
        self_test(api_key)
        print()
        print("=" * 64)
        print("ShipDeploy worker is LIVE. Paste these into the Agentverse")
        print("hosted agent (hosted_agent.py), then restart the agent:")
        print()
        print(f'  DEPLOY_WORKER_URL = "{public_url}"')
        print(f'  WORKER_API_KEY    = "{api_key}"')
        print()
        print("Then open https://asi1.ai/ai/shipdeploy and send: deploy demo")
        print("Keep this window open. Ctrl+C stops the worker and tunnel.")
        print("=" * 64)
        worker.wait()
    except KeyboardInterrupt:
        log("Stopping...")
    finally:
        for proc in (tunnel, worker):
            if proc and proc.poll() is None:
                proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
