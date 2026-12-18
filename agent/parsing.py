"""Pure message-parsing and reply-formatting logic for the ShipDeploy agent.

Kept free of uAgents imports so it can be unit-tested on its own, and so the
agent's core job (deploy -> live URL) never depends on an LLM being up.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_REPO = r"([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)"
GITHUB_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_-]+)/" + _REPO +
    r"(?:/[^\s<>()\[\]{}\"'.,;!?]*)?(?:\?[^\s<>()\[\]{}\"'.,;!?]*)?"
    r"(?=[\s<>()\[\]{}\"'.,;!?]|$)"
)
GITHUB_SSH_RE = re.compile(
    r"git@github\.com:([A-Za-z0-9_-]+)/" + _REPO + r"(?=[\s<>()\[\]{}\"'.,;!?]|$)"
)
OTHER_HOST_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(gitlab\.com|bitbucket\.org|gitee\.com|codeberg\.org)/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)"
)
DEPLOYMENT_ID_RE = re.compile(r"\b([a-z0-9][a-z0-9-]{2,}-[0-9a-f]{6})\b")

EXAMPLE_REPO = "https://github.com/mdn/beginner-html-site-styled"


@dataclass
class Command:
    kind: str  # deploy | demo | status | logs | redeploy | help | unsupported_host | chat
    repo_url: Optional[str] = None
    deployment_id: Optional[str] = None
    host: Optional[str] = None


def extract_github_url(text: str) -> Optional[str]:
    m = GITHUB_SSH_RE.search(text or "") or GITHUB_URL_RE.search(text or "")
    if not m:
        return None
    owner, repo = m.group(1), m.group(2).rstrip(".")
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not owner or not repo or owner in (".", "..") or repo in (".", ".."):
        return None
    return f"https://github.com/{owner}/{repo}"


def extract_other_host(text: str) -> Optional[str]:
    m = OTHER_HOST_RE.search(text or "")
    return m.group(1) if m else None


_GREETINGS = {"hi", "hello", "hey", "hiya", "yo", "你好", "您好", "哈喽", "嗨"}


def _is_greeting(lower: str) -> bool:
    cleaned = lower.strip(" \t\r\n!！。.~～,，")
    if cleaned in _GREETINGS:
        return True
    return bool(re.fullmatch(r"(hi|hello|hey)( there| everyone| all)?", cleaned))


def parse_command(text: str) -> Command:
    raw = (text or "").strip()
    lower = raw.lower()

    repo_url = extract_github_url(raw)
    if repo_url:
        return Command(kind="deploy", repo_url=repo_url)

    other_host = extract_other_host(raw)
    if other_host:
        return Command(kind="unsupported_host", host=other_host)

    id_match = DEPLOYMENT_ID_RE.search(lower)
    deployment_id = id_match.group(1) if id_match else None

    if re.search(r"\bredeploy\b|\bre-deploy\b|\bdeploy again\b|重新部署|再部署|重新发布", lower):
        return Command(kind="redeploy", deployment_id=deployment_id)
    if re.search(r"\blogs?\b|日志", lower):
        return Command(kind="logs", deployment_id=deployment_id)
    if re.search(r"\bstatus\b|\bis it (live|up|running)\b|\bhealth\b|状态|还在线|健康", lower):
        return Command(kind="status", deployment_id=deployment_id)
    if re.search(r"\bdemo\b|\btry (it|one|an example)\b|\bexample\b|演示|示例|试一下|试一试", lower):
        return Command(kind="demo")
    if (
        re.search(r"\bhelp\b|\bwhat can you do\b|\bhow (does|do) (this|it) work\b|你能做什么|能做什么|怎么用|如何使用|帮助", lower)
        or _is_greeting(lower)
    ):
        return Command(kind="help")
    if re.search(r"\bdeploy\b|\bship\b|\blaunch\b|\bpublish\b|\bhost\b|部署|上线|发布|托管", lower) or "github.com" in lower:
        # Wants a deploy but gave no usable repo URL.
        return Command(kind="deploy", repo_url=None)
    return Command(kind="chat")


# --------------------------------------------------------------------------
# Reply formatting
# --------------------------------------------------------------------------


def format_help(demo_repo: str = EXAMPLE_REPO) -> str:
    return (
        "Hi, I'm ShipDeploy. Hire me in this chat and I'll deploy your web app and hand you a live URL.\n\n"
        "Send me a public GitHub repo and I'll do the rest:\n"
        f"• deploy {demo_repo}\n"
        "• or just paste any github.com/owner/repo link\n\n"
        "I support static sites (index.html), Node apps (Vite/React/Express/Next), "
        "Python apps (FastAPI/Flask/Django), and repos with a Dockerfile.\n\n"
        "After a deploy you can ask me:\n"
        "• status — is my app live and healthy?\n"
        "• logs — show the build/deploy logs\n"
        "• redeploy — ship the latest commit again\n\n"
        "Want to see it work first? Say: deploy demo"
    )


def format_need_repo() -> str:
    return (
        "I can deploy that for you — I just need the code. "
        "Send me a public GitHub repository URL, like:\n"
        f"deploy {EXAMPLE_REPO}\n\n"
        "Or say “deploy demo” and I'll deploy a sample site so you can see the live URL come back."
    )


def format_unsupported_host(host: str) -> str:
    return (
        f"I deploy public GitHub repositories, and that link is on {host}, which I can't clone yet.\n\n"
        "Two quick options:\n"
        "• Push or mirror the same code to a public GitHub repo and send me that link — I'll deploy it right away.\n"
        "• Or say “deploy demo” and I'll deploy a sample site now so you can see the live URL come back.\n\n"
        f"Example: deploy {EXAMPLE_REPO}"
    )


def _stack_label(dep: dict) -> str:
    kind = (dep.get("stack") or {}).get("kind", "unknown")
    labels = {
        "static": "static site",
        "node-static": "Node app (built and served as a static site)",
        "node-server": "Node server",
        "python-server": "Python server",
        "dockerfile": "Dockerfile app",
    }
    return labels.get(kind, kind)


def format_deploy_result(dep: dict) -> str:
    status = dep.get("status")
    dep_id = dep.get("id", "")
    repo = dep.get("repo_url", "")
    if status == "live":
        health = dep.get("health") or {}
        health_line = "Health check: PASS ✅" if health.get("ok") else "Health check: see status"
        return (
            f"✅ Deployed! Your app is live:\n{dep.get('live_url', '')}\n\n"
            f"Repo: {repo}\n"
            f"Stack: {_stack_label(dep)}\n"
            f"{health_line}\n"
            f"Deployment ID: {dep_id}\n\n"
            "Open the URL to see it running. In this chat you can now say:\n"
            "• status — check it's still healthy\n"
            "• logs — see exactly what the build did\n"
            "• redeploy — ship the newest commit"
        )
    if status == "plan_ready":
        dockerfile = dep.get("dockerfile", "")
        return (
            f"📦 Deployment package ready for {repo}.\n\n"
            f"Stack: {_stack_label(dep)}\n"
            f"Deployment ID: {dep_id}\n\n"
            f"{dep.get('plan', '')}\n\n"
            f"Dockerfile:\n```dockerfile\n{dockerfile}```\n"
            "Say “redeploy” after the worker host has Docker and I'll bring it live."
        )
    if status == "failed":
        logs = dep.get("logs") or []
        tail = "\n".join(logs[-6:])
        return (
            f"⚠️ I couldn't deploy {repo} this time.\n\n"
            f"Reason: {dep.get('error', 'unknown error')}\n\n"
            f"Last log lines:\n{tail}\n\n"
            "Fix the issue in the repo (or send me a different repo) and say “redeploy” — "
            "or send “logs” for the full build log."
        )
    return (
        f"⏳ Deployment {dep_id} is still {status}. "
        "Give it a few seconds and say “status” and I'll report back with the live URL."
    )


def format_status(dep: dict) -> str:
    health = dep.get("health") or {}
    lines = [
        f"Deployment {dep.get('id', '')}",
        f"Repo: {dep.get('repo_url', '')}",
        f"Status: {dep.get('status', '')}",
        f"Stack: {_stack_label(dep)}",
    ]
    if dep.get("live_url"):
        lines.append(f"Live URL: {dep['live_url']}")
    if health:
        lines.append(f"Health: {'PASS ✅' if health.get('ok') else 'FAIL'} ({health.get('detail', '')}, checked {health.get('checked_at', '')})")
    if dep.get("error"):
        lines.append(f"Error: {dep['error']}")
    lines.append(f"Updated: {dep.get('updated_at', '')}")
    return "\n".join(lines)


def format_logs(dep_id: str, logs: list, status: str = "") -> str:
    if not logs:
        return f"No logs yet for {dep_id}."
    body = "\n".join(logs[-25:])
    return f"Logs for {dep_id} (status: {status}):\n{body}"


def format_no_deployment() -> str:
    return (
        "I don't have a deployment for you yet in this chat. "
        "Send me a GitHub repo URL and I'll deploy it, e.g.:\n"
        f"deploy {EXAMPLE_REPO}"
    )
