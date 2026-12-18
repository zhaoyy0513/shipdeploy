"""ShipDeploy deploy engine.

Core logic for turning a public GitHub repository into a live URL:

1. Validate + shallow-clone the repository (public GitHub only).
2. Detect the stack (static site, Node static build, Node server, Python server).
3. Deploy it:
   - static / Node static build -> files are served by the worker at /apps/<id>/
   - Node server -> started as a subprocess, proxied by the worker at /apps/<id>/
   - Python server -> run in Docker when Docker is available, otherwise a
     ready-to-run Dockerfile + deployment plan is produced (status plan_ready)
4. Health-check the result and keep timestamped logs for every step.

The engine has no web-framework dependency so it can be unit-tested directly.
The FastAPI worker in worker.py is a thin HTTP layer on top of it.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
import uuid
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# --------------------------------------------------------------------------
# Configuration (all overridable via environment)
# --------------------------------------------------------------------------

DATA_DIR = Path(os.getenv("SHIPDEPLOY_DATA_DIR", Path(__file__).parent / "data"))
CLONE_TIMEOUT_S = int(os.getenv("SHIPDEPLOY_CLONE_TIMEOUT_S", "120"))
BUILD_TIMEOUT_S = int(os.getenv("SHIPDEPLOY_BUILD_TIMEOUT_S", "300"))
MAX_REPO_BYTES = int(os.getenv("SHIPDEPLOY_MAX_REPO_MB", "200")) * 1024 * 1024
MAX_DEPLOYMENTS = int(os.getenv("SHIPDEPLOY_MAX_DEPLOYMENTS", "50"))
ALLOW_LOCAL = os.getenv("SHIPDEPLOY_ALLOW_LOCAL", "0") == "1"  # tests/dev only
USE_DOCKER = os.getenv("SHIPDEPLOY_USE_DOCKER", "auto")  # auto | 1 | 0
SERVER_PORT_START = int(os.getenv("SHIPDEPLOY_PORT_START", "9100"))
# Small free hosts (Railway trial 1 GB, Render free 512 MB) cannot run two
# npm builds at once without OOMing, so builds default to one at a time.
MAX_CONCURRENT_BUILDS = max(1, int(os.getenv("SHIPDEPLOY_MAX_CONCURRENT_BUILDS", "1")))
# Live Node servers hold RAM indefinitely; cap them on small hosts by
# stopping the oldest server deployment when a new one starts.
MAX_LIVE_SERVERS = max(1, int(os.getenv("SHIPDEPLOY_MAX_LIVE_SERVERS", "3")))

GITHUB_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?(?:[/?#].*)?$"
)
SSH_RE = re.compile(r"^git@github\.com:([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_github_url(raw: str) -> tuple[str, str, str]:
    """Return (owner, repo, clone_url) or raise ValueError.

    Only public github.com repositories are accepted. Anything else is
    rejected so the worker can never be pointed at an arbitrary host.
    """
    text = (raw or "").strip().strip("<>()[]{}\"'.,;")
    m = GITHUB_RE.match(text) or SSH_RE.match(text)
    if not m:
        raise ValueError(
            "Only public GitHub repository URLs are supported, "
            "e.g. https://github.com/owner/repo"
        )
    owner, repo = m.group(1), m.group(2)
    if owner in {".", ".."} or repo in {".", ".."}:
        raise ValueError("Invalid GitHub repository URL")
    return owner, repo, f"https://github.com/{owner}/{repo}.git"


def make_deployment_id(owner: str, repo: str, repo_url: str) -> str:
    base = re.sub(r"[^a-z0-9-]+", "-", f"{owner}-{repo}".lower()).strip("-")
    digest = hashlib.sha256(repo_url.encode()).hexdigest()[:6]
    return f"{base}-{digest}"


# --------------------------------------------------------------------------
# Stack detection + Dockerfile generation
# --------------------------------------------------------------------------


@dataclass
class StackInfo:
    kind: str  # static | node-static | node-server | python-server | unknown
    details: dict = field(default_factory=dict)


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return {}


def find_static_root(root: Path) -> Optional[Path]:
    """Locate the directory that should be served as a static site."""
    for candidate in (root, root / "public", root / "docs", root / "dist", root / "build", root / "out"):
        if (candidate / "index.html").is_file():
            return candidate
    # Shallow search (depth <= 2), skipping dependency/build noise.
    skip = {"node_modules", ".git", "vendor", "__pycache__"}
    for depth in (1, 2):
        for path in root.rglob("index.html"):
            rel = path.relative_to(root)
            if len(rel.parts) - 1 != depth:
                continue
            if any(part in skip for part in rel.parts):
                continue
            return path.parent
    return None


def detect_stack(root: Path) -> StackInfo:
    pkg = root / "package.json"
    if pkg.is_file():
        data = _read_json(pkg)
        scripts = data.get("scripts", {}) if isinstance(data, dict) else {}
        deps = {}
        if isinstance(data, dict):
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        details = {
            "package_name": data.get("name") if isinstance(data, dict) else None,
            "scripts": sorted(scripts.keys()),
            "framework_hints": [
                name
                for name in ("next", "vite", "react", "vue", "@angular/core", "express", "fastify")
                if name in deps
            ],
        }
        if "next" in deps:
            details["runtime"] = "next"
            return StackInfo("node-server", details)
        if "build" in scripts:
            details["build_script"] = scripts["build"]
            return StackInfo("node-static", details)
        if "start" in scripts:
            details["start_script"] = scripts["start"]
            return StackInfo("node-server", details)
        return StackInfo("node-server", details)

    py_markers = [
        name
        for name in ("requirements.txt", "pyproject.toml", "Pipfile", "app.py", "main.py", "manage.py")
        if (root / name).exists()
    ]
    if py_markers:
        details = {"markers": py_markers}
        req_text = ""
        if (root / "requirements.txt").is_file():
            req_text = (root / "requirements.txt").read_text(encoding="utf-8", errors="ignore").lower()
        for fw in ("fastapi", "flask", "django"):
            if fw in req_text:
                details["framework"] = fw
                break
        entry = None
        for name in ("main.py", "app.py"):
            if (root / name).is_file():
                entry = name
                break
        details["entry"] = entry
        return StackInfo("python-server", details)

    static_root = find_static_root(root)
    if static_root is not None:
        return StackInfo("static", {"site_root": str(static_root.relative_to(root)) or "."})

    if (root / "Dockerfile").is_file():
        return StackInfo("dockerfile", {"dockerfile": "Dockerfile"})

    return StackInfo("unknown", {})


def generate_dockerfile(stack: StackInfo) -> str:
    if stack.kind == "static":
        site_root = stack.details.get("site_root", ".")
        copy_src = "." if site_root == "." else site_root
        return (
            "FROM nginx:alpine\n"
            f"COPY {copy_src}/ /usr/share/nginx/html/\n"
            "EXPOSE 80\n"
        )
    if stack.kind == "node-static":
        return (
            "FROM node:22-alpine AS build\n"
            "WORKDIR /app\n"
            "COPY package*.json ./\n"
            "RUN npm install --no-audit --no-fund\n"
            "COPY . .\n"
            "RUN npm run build\n\n"
            "FROM nginx:alpine\n"
            "COPY --from=build /app/dist /usr/share/nginx/html\n"
            "# If your build output is build/ or out/, change the COPY line above.\n"
            "EXPOSE 80\n"
        )
    if stack.kind == "node-server":
        start = "npm start"
        if stack.details.get("runtime") == "next":
            start = "npm run build && npm start"
        return (
            "FROM node:22-alpine\n"
            "WORKDIR /app\n"
            "COPY package*.json ./\n"
            "RUN npm install --no-audit --no-fund --omit=dev\n"
            "COPY . .\n"
            "ENV PORT=3000\n"
            "EXPOSE 3000\n"
            f'CMD ["sh", "-c", "{start}"]\n'
        )
    if stack.kind == "python-server":
        entry = stack.details.get("entry") or "main.py"
        module = entry[:-3] if entry.endswith(".py") else "main"
        fw = stack.details.get("framework")
        if fw == "django":
            cmd = '["python", "manage.py", "runserver", "0.0.0.0:8000"]'
        elif fw == "flask":
            cmd = f'["python", "{entry}"]'
        else:
            cmd = f'["uvicorn", "{module}:app", "--host", "0.0.0.0", "--port", "8000"]'
        return (
            "FROM python:3.12-slim\n"
            "WORKDIR /app\n"
            "COPY requirements.txt ./\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n"
            "COPY . .\n"
            "EXPOSE 8000\n"
            f"CMD {cmd}\n"
        )
    return (
        "# ShipDeploy could not auto-detect a runnable stack for this repo.\n"
        "# Add a Dockerfile, a package.json with build/start scripts, or an\n"
        "# index.html static site, then redeploy.\n"
    )


# --------------------------------------------------------------------------
# Deployment record + store
# --------------------------------------------------------------------------


@dataclass
class Deployment:
    id: str
    repo_url: str
    owner: str
    repo: str
    status: str = "queued"  # queued|cloning|building|live|plan_ready|failed
    stack: dict = field(default_factory=dict)
    live_path: str = ""
    dockerfile: str = ""
    plan: str = ""
    error: str = ""
    port: Optional[int] = None
    pid: Optional[int] = None
    container: str = ""
    health: dict = field(default_factory=dict)
    logs: list = field(default_factory=list)
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    def log(self, message: str) -> None:
        self.logs.append(f"[{_now()}] {message}")
        self.logs = self.logs[-300:]
        self.updated_at = _now()

    def public_dict(self, public_base: str = "") -> dict:
        data = asdict(self)
        data.pop("pid", None)
        data.pop("container", None)
        data["live_url"] = f"{public_base.rstrip('/')}{self.live_path}" if self.live_path else ""
        return data


class DeploymentStore:
    """JSON-file backed store. Simple on purpose: one worker, hackathon scale."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.file = self.data_dir / "deployments.json"
        self._lock = threading.Lock()
        self._items: dict[str, Deployment] = {}
        self._load()

    def _load(self) -> None:
        if self.file.is_file():
            try:
                raw = json.loads(self.file.read_text(encoding="utf-8"))
                for item in raw:
                    dep = Deployment(**item)
                    # A restarted worker cannot proxy to processes it no longer
                    # owns; server deployments need a redeploy after restart.
                    if dep.status == "live" and dep.stack.get("kind") in ("node-server", "python-server", "dockerfile"):
                        dep.status = "failed"
                        dep.error = "Worker restarted; redeploy to bring this server back."
                        dep.pid = None
                    self._items[dep.id] = dep
            except Exception:
                self._items = {}

    def _save_locked(self) -> None:
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps([asdict(d) for d in self._items.values()], indent=2), encoding="utf-8")
        tmp.replace(self.file)

    def save(self, dep: Deployment) -> None:
        with self._lock:
            dep.updated_at = _now()
            self._items[dep.id] = dep
            self._save_locked()

    def get(self, deployment_id: str) -> Optional[Deployment]:
        with self._lock:
            return self._items.get(deployment_id)

    def list(self) -> list[Deployment]:
        with self._lock:
            return sorted(self._items.values(), key=lambda d: d.created_at, reverse=True)

    def count(self) -> int:
        with self._lock:
            return len(self._items)

    def next_port(self) -> int:
        import socket

        used = {d.port for d in self.list() if d.port}
        port = SERVER_PORT_START
        while True:
            if port not in used:
                # Also skip ports bound by processes outside this store
                # (e.g. a server left over from a previous worker run).
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                    try:
                        sock.bind(("127.0.0.1", port))
                        return port
                    except OSError:
                        pass
            port += 1


# --------------------------------------------------------------------------
# Process helpers
# --------------------------------------------------------------------------


def _clean_env(extra: Optional[dict] = None) -> dict:
    """Environment for untrusted repo code: no inherited secrets, ever."""
    env = {
        "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        "HOME": "/tmp/shipdeploy-home",
        "LANG": "C.UTF-8",
        "NODE_ENV": "production",
        "CI": "true",
        "npm_config_audit": "false",
        "npm_config_fund": "false",
    }
    # Hosts with little RAM set NODE_OPTIONS (e.g. --max-old-space-size=384)
    # in the container env; pass that one tuning knob through to builds.
    if os.environ.get("NODE_OPTIONS"):
        env["NODE_OPTIONS"] = os.environ["NODE_OPTIONS"]
    if extra:
        env.update(extra)
    return env


def _run(cmd: list[str], cwd: Path, dep: Deployment, timeout: int, extra_env: Optional[dict] = None) -> int:
    dep.log(f"$ {' '.join(cmd)}")
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            env=_clean_env(extra_env),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        dep.log(f"Command timed out after {timeout}s: {' '.join(cmd)}")
        return 124
    except FileNotFoundError as exc:
        dep.log(f"Command not found: {exc}")
        return 127
    out = (proc.stdout or "") + (proc.stderr or "")
    for line in out.strip().splitlines()[-40:]:
        dep.log(line[:500])
    dep.log(f"Exit code: {proc.returncode}")
    return proc.returncode


def _dir_size(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if p.is_file() and not p.is_symlink():
            try:
                total += p.stat().st_size
            except OSError:
                pass
    return total


def _fetch_repo_zip(owner: str, repo: str, repo_dir: Path, dep: Deployment) -> bool:
    """Fallback when git clone is blocked: download the repo zip from GitHub.

    Some hosts block the git smart protocol while plain HTTPS works, so a
    codeload zip keeps deployments working there. Only public github.com
    repos reach this point (parse_github_url already validated the URL).
    """
    url = f"https://codeload.github.com/{owner}/{repo}/zip/HEAD"
    dep.log(f"git clone unavailable; fetching repository zip from {url}")
    zip_path = repo_dir.parent / "repo.zip"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "ShipDeploy-Worker/0.1"})
        with urllib.request.urlopen(req, timeout=CLONE_TIMEOUT_S) as resp, open(zip_path, "wb") as fh:
            shutil.copyfileobj(resp, fh, length=1024 * 256)
        if zip_path.stat().st_size > MAX_REPO_BYTES:
            dep.log("Repository zip exceeds the size limit.")
            return False
        extract_dir = repo_dir.parent / "zip-extract"
        extract_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as zf:
            base = extract_dir.resolve()
            for member in zf.namelist():
                target = (extract_dir / member).resolve()
                if not str(target).startswith(str(base)):
                    dep.log("Repository zip contains an unsafe path; aborting.")
                    return False
            zf.extractall(extract_dir)
        children = [p for p in extract_dir.iterdir() if p.is_dir()]
        if len(children) != 1:
            dep.log("Repository zip has an unexpected layout; aborting.")
            return False
        shutil.move(str(children[0]), str(repo_dir))
        dep.log("Repository zip downloaded and extracted.")
        return True
    except Exception as exc:  # network, zip, or filesystem failure
        dep.log(f"Repository zip fetch failed: {exc}")
        return False
    finally:
        zip_path.unlink(missing_ok=True)


def _docker_available() -> bool:
    if USE_DOCKER == "0":
        return False
    if shutil.which("docker") is None:
        return False
    try:
        proc = subprocess.run(["docker", "info"], capture_output=True, timeout=10)
        return proc.returncode == 0
    except Exception:
        return False


# --------------------------------------------------------------------------
# Engine
# --------------------------------------------------------------------------


class DeployEngine:
    def __init__(self, store: Optional[DeploymentStore] = None, data_dir: Path = DATA_DIR):
        self.store = store or DeploymentStore(data_dir)
        self.data_dir = Path(data_dir)
        self.serve_dir = self.data_dir / "sites"
        self.work_dir = self.data_dir / "work"
        self.serve_dir.mkdir(parents=True, exist_ok=True)
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._processes: dict[str, subprocess.Popen] = {}
        self._build_semaphore = threading.Semaphore(MAX_CONCURRENT_BUILDS)

    # -- lifecycle ---------------------------------------------------------

    def create_deployment(self, repo_url: str) -> Deployment:
        if ALLOW_LOCAL and (repo_url.startswith("file://") or os.path.isdir(repo_url)):
            local = Path(repo_url.removeprefix("file://")).resolve()
            owner, repo = "local", local.name
            dep = Deployment(
                id=make_deployment_id(owner, repo, str(local)) + "-" + uuid.uuid4().hex[:4],
                repo_url=str(local),
                owner=owner,
                repo=repo,
            )
            dep.live_path = f"/apps/{dep.id}/"
            self.store.save(dep)
            return dep

        owner, repo, clone_url = parse_github_url(repo_url)
        if self.store.count() >= MAX_DEPLOYMENTS:
            raise ValueError(f"Deployment limit reached ({MAX_DEPLOYMENTS}). Redeploy an existing app instead.")
        dep_id = make_deployment_id(owner, repo, clone_url)
        existing = self.store.get(dep_id)
        if existing is not None:
            return existing  # same repo -> same deployment; caller can redeploy
        dep = Deployment(id=dep_id, repo_url=clone_url, owner=owner, repo=repo)
        dep.live_path = f"/apps/{dep.id}/"
        self.store.save(dep)
        return dep

    def deploy(self, dep: Deployment) -> Deployment:
        """Run the full deploy synchronously. The worker calls this in a thread."""
        with self._build_semaphore:
            try:
                self._deploy_inner(dep)
            except Exception as exc:  # never leave a deployment stuck mid-state
                dep.status = "failed"
                dep.error = f"Unexpected deploy error: {exc}"
                dep.log(dep.error)
            self.store.save(dep)
            return dep

    def _deploy_inner(self, dep: Deployment) -> None:
        self.stop_runtime(dep)
        work = self.work_dir / dep.id
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True, exist_ok=True)
        repo_dir = work / "repo"

        dep.status = "cloning"
        dep.error = ""
        dep.log(f"Deploying {dep.repo_url}")
        self.store.save(dep)

        if ALLOW_LOCAL and os.path.isdir(dep.repo_url):
            shutil.copytree(dep.repo_url, repo_dir, ignore=shutil.ignore_patterns(".git"))
            dep.log("Copied local repository (dev/test mode).")
        else:
            rc = _run(
                ["git", "clone", "--depth", "1", "--single-branch", dep.repo_url, str(repo_dir)],
                work,
                dep,
                CLONE_TIMEOUT_S,
            )
            if rc != 0 and not _fetch_repo_zip(dep.owner, dep.repo, repo_dir, dep):
                dep.status = "failed"
                dep.error = "Could not clone the repository. Check that it is public and the URL is correct."
                return

        size = _dir_size(repo_dir)
        dep.log(f"Repository size: {size / 1024 / 1024:.1f} MB")
        if size > MAX_REPO_BYTES:
            dep.status = "failed"
            dep.error = f"Repository is larger than the {MAX_REPO_BYTES // 1024 // 1024} MB limit."
            return

        stack = detect_stack(repo_dir)
        dep.stack = {"kind": stack.kind, **stack.details}
        dep.dockerfile = generate_dockerfile(stack)
        dep.log(f"Detected stack: {stack.kind} {stack.details}")
        self.store.save(dep)

        if stack.kind == "static":
            self._deploy_static(dep, repo_dir, repo_dir / stack.details.get("site_root", "."))
        elif stack.kind == "node-static":
            self._deploy_node_static(dep, repo_dir)
        elif stack.kind == "node-server":
            self._deploy_node_server(dep, repo_dir, stack)
        elif stack.kind in ("python-server", "dockerfile"):
            self._deploy_container_or_plan(dep, repo_dir, stack)
        else:
            dep.status = "failed"
            dep.error = (
                "ShipDeploy could not detect a deployable app in this repo. "
                "Supported: static sites (index.html), Node apps (package.json with a build or start script), "
                "Python apps (requirements.txt), or a Dockerfile."
            )
            dep.plan = dep.dockerfile
            dep.log(dep.error)
            return

        if dep.status == "live":
            self._health_check(dep, repo_dir)

    # -- per-stack deployers ----------------------------------------------

    def _deploy_static(self, dep: Deployment, repo_dir: Path, site_root: Path) -> None:
        dest = self.serve_dir / dep.id
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(site_root, dest, ignore=shutil.ignore_patterns(".git", "node_modules"))
        dep.status = "live"
        dep.log(f"Static site published at {dep.live_path}")

    def _deploy_node_static(self, dep: Deployment, repo_dir: Path) -> None:
        dep.status = "building"
        self.store.save(dep)
        install_cmd = ["npm", "ci", "--no-audit", "--no-fund"] if (repo_dir / "package-lock.json").exists() else ["npm", "install", "--no-audit", "--no-fund"]
        rc = _run(install_cmd, repo_dir, dep, BUILD_TIMEOUT_S)
        if rc != 0:
            dep.status = "failed"
            dep.error = "npm install failed. See logs for the exact error."
            return
        rc = _run(["npm", "run", "build"], repo_dir, dep, BUILD_TIMEOUT_S)
        if rc != 0:
            dep.status = "failed"
            dep.error = "npm run build failed. See logs for the exact error."
            return
        for name in ("dist", "build", "out", "public"):
            out = repo_dir / name
            if (out / "index.html").is_file():
                dep.log(f"Build output found in {name}/")
                self._deploy_static(dep, repo_dir, out)
                return
        dep.status = "failed"
        dep.error = "Build finished but no index.html was found in dist/, build/, out/ or public/."

    def _enforce_live_server_cap(self, starting_id: str) -> None:
        """Stop the oldest live server deployments beyond MAX_LIVE_SERVERS.

        Static sites cost no RAM and are never stopped. Server deployments
        keep a Node/container process resident, so on a 512 MB–1 GB host a
        few judged apps could otherwise OOM the worker itself. Stopped
        deployments are marked failed with a redeploy hint, never silently
        left claiming to be live.
        """
        live_servers = [
            d
            for d in self.store.list()
            if d.id != starting_id and d.status == "live" and d.stack.get("kind") in ("node-server", "python-server", "dockerfile")
        ]
        live_servers.sort(key=lambda d: d.created_at)
        while len(live_servers) >= MAX_LIVE_SERVERS:
            oldest = live_servers.pop(0)
            self.stop_runtime(oldest)
            oldest.status = "failed"
            oldest.error = "Stopped to free memory for a newer deployment on this small host; say redeploy to bring it back."
            oldest.log(oldest.error)
            self.store.save(oldest)

    def _deploy_node_server(self, dep: Deployment, repo_dir: Path, stack: StackInfo) -> None:
        if _docker_available():
            self._deploy_container_or_plan(dep, repo_dir, stack, container_port=3000)
            return
        dep.status = "building"
        self.store.save(dep)
        install_cmd = ["npm", "ci", "--no-audit", "--no-fund", "--omit=dev"] if (repo_dir / "package-lock.json").exists() else ["npm", "install", "--no-audit", "--no-fund", "--omit=dev"]
        rc = _run(install_cmd, repo_dir, dep, BUILD_TIMEOUT_S)
        if rc != 0:
            dep.status = "failed"
            dep.error = "npm install failed. See logs for the exact error."
            return
        if stack.details.get("runtime") == "next":
            rc = _run(["npm", "run", "build"], repo_dir, dep, BUILD_TIMEOUT_S)
            if rc != 0:
                dep.status = "failed"
                dep.error = "next build failed. See logs for the exact error."
                return
        self._enforce_live_server_cap(dep.id)
        port = self.store.next_port()
        dep.port = port
        log_file = self.work_dir / dep.id / "server.log"
        fh = open(log_file, "ab")
        proc = subprocess.Popen(
            ["npm", "start"],
            cwd=str(repo_dir),
            env=_clean_env({"PORT": str(port)}),
            stdout=fh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self._processes[dep.id] = proc
        dep.pid = proc.pid
        dep.log(f"Started server process {proc.pid} on port {port}; waiting for it to answer…")
        if self._wait_for_port(port, timeout=45):
            dep.status = "live"
            dep.log(f"Server is answering on port {port}; proxied at {dep.live_path}")
        else:
            dep.status = "failed"
            dep.error = "Server process started but did not answer HTTP requests within 45s. See logs."
            self._append_server_log(dep)

    def _deploy_container_or_plan(self, dep: Deployment, repo_dir: Path, stack: StackInfo, container_port: int = 8000) -> None:
        dockerfile_path = repo_dir / "Dockerfile"
        if not dockerfile_path.is_file():
            dockerfile_path.write_text(dep.dockerfile, encoding="utf-8")
            dep.log("Generated Dockerfile for this stack.")
        if not _docker_available():
            dep.status = "plan_ready"
            dep.plan = (
                "Deployment package is ready: the Dockerfile below builds and runs this app. "
                "Run the ShipDeploy worker on a host with Docker (for example your Luxor Linux VM) "
                "and redeploy to get a live URL, or run: docker build -t app . && docker run -p 8000:"
                f"{container_port} app"
            )
            dep.log("Docker is not available on this worker host; deployment package ready (plan_ready).")
            return
        dep.status = "building"
        self.store.save(dep)
        image = f"shipdeploy-{dep.id}"
        rc = _run(["docker", "build", "-t", image, "."], repo_dir, dep, BUILD_TIMEOUT_S)
        if rc != 0:
            dep.status = "failed"
            dep.error = "docker build failed. See logs for the exact error."
            return
        self._enforce_live_server_cap(dep.id)
        port = self.store.next_port()
        dep.port = port
        container = f"shipdeploy-{dep.id}"
        dep.container = container
        rc = _run(
            ["docker", "run", "-d", "--name", container, "--restart", "unless-stopped", "-p", f"127.0.0.1:{port}:{container_port}", image],
            repo_dir,
            dep,
            60,
        )
        if rc != 0:
            dep.status = "failed"
            dep.error = "docker run failed. See logs for the exact error."
            return
        if self._wait_for_port(port, timeout=45):
            dep.status = "live"
            dep.log(f"Container is answering on port {port}; proxied at {dep.live_path}")
        else:
            dep.status = "failed"
            dep.error = "Container started but did not answer HTTP requests within 45s. See logs."

    # -- runtime management -------------------------------------------------

    def _wait_for_port(self, port: int, timeout: int = 45) -> bool:
        import urllib.request

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=3) as resp:
                    if resp.status < 500:
                        return True
            except Exception:
                time.sleep(1.5)
        return False

    def _append_server_log(self, dep: Deployment) -> None:
        log_file = self.work_dir / dep.id / "server.log"
        if log_file.is_file():
            try:
                tail = log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-30:]
                for line in tail:
                    dep.log(line[:500])
            except OSError:
                pass

    def stop_runtime(self, dep: Deployment) -> None:
        proc = self._processes.pop(dep.id, None)
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), 15)
            except Exception:
                try:
                    proc.terminate()
                except Exception:
                    pass
        if dep.container:
            subprocess.run(["docker", "rm", "-f", dep.container], capture_output=True, timeout=30)
            dep.container = ""
        dep.pid = None

    def _health_check(self, dep: Deployment, repo_dir: Path) -> None:
        ok = False
        detail = ""
        kind = dep.stack.get("kind")
        if kind in ("static", "node-static"):
            index = self.serve_dir / dep.id / "index.html"
            ok = index.is_file() and index.stat().st_size > 0
            detail = "index.html present and non-empty" if ok else "index.html missing"
        elif dep.port:
            ok = self._wait_for_port(dep.port, timeout=10)
            detail = f"HTTP probe on port {dep.port}: {'ok' if ok else 'no answer'}"
        dep.health = {"checked_at": _now(), "ok": ok, "detail": detail}
        dep.log(f"Health check: {'PASS' if ok else 'FAIL'} ({detail})")
        if not ok:
            dep.status = "failed"
            dep.error = f"Deployment finished but the health check failed: {detail}"

    # -- serving ------------------------------------------------------------

    def static_file(self, dep: Deployment, rel_path: str) -> Optional[Path]:
        """Resolve a request path inside a static deployment, traversal-safe."""
        base = (self.serve_dir / dep.id).resolve()
        target = (base / rel_path).resolve()
        if base != target and base not in target.parents:
            return None
        if target.is_dir():
            target = target / "index.html"
        if target.is_file():
            return target
        # SPA fallback: extensionless routes get index.html (React/Vue routers).
        if "." not in Path(rel_path).name:
            index = base / "index.html"
            if index.is_file():
                return index
        return None
