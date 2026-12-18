"""ShipDeploy — Agentverse Hosted Agent version (single file).

Use this if you create a Hosted Agent in the Agentverse Build tab instead of
running agent.py locally with a mailbox:

1. Edit WORKER_URL (and WORKER_API_KEY if your worker uses one) below to point
   at your publicly reachable ShipDeploy worker.
2. Paste this whole file into the Agentverse Build tab and start the agent.
3. Agentverse injects ASI1_BASE_URL / ASI1_API_KEY for Hosted Agents, so no
   API key needs to be pasted here.

This file is intentionally self-contained (standard library + uAgents +
OpenAI client only). The local mailbox version in agent.py shares the same
logic via parsing.py / deploy_client.py.
"""

import asyncio
import json
import os
import re
import urllib.request
from datetime import datetime
from uuid import uuid4

from openai import OpenAI
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

# ---------------------------------------------------------------------------
# EDIT THESE LINES before pasting into Agentverse.
# WORKER_URL must be reachable from the internet (your Luxor VM / tunnel).
# For the Nebius Power-Up, also set NEBIUS_API_KEY and NEBIUS_MODEL_ID
# (an active model ID from https://dev.nebius.com/token-factory) in the
# hosted agent's environment; without them the agent still deploys, it
# just sends no Nebius summary badge.
# ---------------------------------------------------------------------------
WORKER_URL = os.environ.get("DEPLOY_WORKER_URL", "https://YOUR-WORKER-HOST.example.com").rstrip("/")
WORKER_API_KEY = os.environ.get("WORKER_API_KEY", "")
DEMO_REPO_URL = os.environ.get("DEMO_REPO_URL", "https://github.com/mdn/beginner-html-site-styled")

# Agentverse injects both variables into Hosted Agents.
client = OpenAI(
    base_url=os.environ.get("ASI1_BASE_URL", "https://api.asi1.ai/v1"),
    api_key=os.environ.get("ASI1_API_KEY", ""),
)

agent = Agent()
protocol = Protocol(spec=chat_protocol_spec)

SYSTEM_PROMPT = (
    "You are ShipDeploy, an agent people hire in chat to deploy web apps. "
    "You deploy public GitHub repositories and return a live URL with a health check. "
    "Answer deployment questions briefly, encourage the user to send a GitHub repo URL, "
    "and never claim a deployment succeeded unless a tool result says so."
)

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


def _extract_repo_url(text: str) -> str | None:
    m = GITHUB_SSH_RE.search(text or "") or GITHUB_URL_RE.search(text or "")
    if not m:
        return None
    repo = m.group(2).rstrip(".")
    if repo.endswith(".git"):
        repo = repo[:-4]
    return f"https://github.com/{m.group(1)}/{repo}" if repo else None


def _is_greeting(lower: str) -> bool:
    cleaned = lower.strip(" \t\r\n!！。.~～,，")
    if cleaned in {"hi", "hello", "hey", "hiya", "yo", "你好", "您好", "哈喽", "嗨"}:
        return True
    return bool(re.fullmatch(r"(hi|hello|hey)( there| everyone| all)?", cleaned))


def create_text_chat(text: str, end_session: bool = False) -> ChatMessage:
    content = [TextContent(type="text", text=text)]
    if end_session:
        content.append(EndSessionContent(type="end-session"))
    return ChatMessage(timestamp=datetime.utcnow(), msg_id=uuid4(), content=content)


class _TransientWorkerError(Exception):
    """Worker unreachable or gateway error: worth waking and retrying."""


def _http(method: str, path: str, payload: dict | None = None, timeout: float = 30) -> dict:
    import urllib.error

    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(f"{WORKER_URL}{path}", data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if WORKER_API_KEY:
        req.add_header("X-API-Key", WORKER_API_KEY)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            detail = json.loads(exc.read().decode()).get("detail", "")
        except Exception:
            pass
        if exc.code in (502, 503, 504):
            raise _TransientWorkerError(f"worker gateway {exc.code}") from exc
        raise RuntimeError(f"Deploy worker returned {exc.code}: {detail}") from exc
    except Exception as exc:  # URLError, timeout, connection reset: cold start territory
        raise _TransientWorkerError(str(exc)) from exc


async def _call(method: str, path: str, payload: dict | None = None, timeout: float = 30) -> dict:
    return await asyncio.to_thread(_http, method, path, payload, timeout)


async def _wake_worker() -> bool:
    """Wait for a sleeping free-tier worker (Render/Railway) to come up.

    Free hosts spin down when idle and take up to ~60s to answer the first
    request. Poll /health with long timeouts for up to ~3 minutes instead
    of reporting the worker dead on the first 30s timeout.
    """
    for timeout in (70, 70, 30):
        try:
            await _call("GET", "/health", timeout=timeout)
            return True
        except Exception:
            await asyncio.sleep(5)
    return False


async def _call_resilient(method: str, path: str, payload: dict | None = None) -> dict:
    """Call the worker, waking it once if the first attempt hits a cold start."""
    try:
        return await _call(method, path, payload)
    except _TransientWorkerError:
        await _wake_worker()
        return await _call(method, path, payload)


async def _wait(dep_id: str) -> dict:
    dep = await _call_resilient("GET", f"/deployments/{dep_id}")
    waited = 0
    while dep.get("status") in ("queued", "cloning", "building") and waited < 900:
        await asyncio.sleep(4)
        waited += 4
        try:
            dep = await _call("GET", f"/deployments/{dep_id}")
        except Exception:
            # A transient poll failure (host restart, gateway blip) must not
            # abandon a deployment that is still building; keep polling.
            continue
    return dep


def _help() -> str:
    return (
        "Hi, I'm ShipDeploy. Hire me in this chat and I'll deploy your web app and hand you a live URL.\n\n"
        f"Send me a public GitHub repo, e.g. deploy {DEMO_REPO_URL}\n\n"
        "I support static sites, Node apps (Vite/React/Express/Next), Python apps, and Dockerfile repos.\n"
        "After a deploy, ask me for status, logs, or redeploy. Or say: deploy demo"
    )


def _format_result(dep: dict) -> str:
    status = dep.get("status")
    if status == "live":
        health = dep.get("health") or {}
        return (
            f"✅ Deployed! Your app is live:\n{dep.get('live_url', '')}\n\n"
            f"Repo: {dep.get('repo_url', '')}\n"
            f"Health check: {'PASS ✅' if health.get('ok') else 'see status'}\n"
            f"Deployment ID: {dep.get('id', '')}\n\n"
            "Say status, logs, or redeploy anytime."
        )
    if status == "plan_ready":
        return (
            f"📦 Deployment package ready for {dep.get('repo_url', '')}.\n\n{dep.get('plan', '')}\n\n"
            f"Dockerfile:\n```dockerfile\n{dep.get('dockerfile', '')}```"
        )
    if status == "failed":
        tail = "\n".join((dep.get("logs") or [])[-6:])
        return f"⚠️ I couldn't deploy {dep.get('repo_url', '')}.\nReason: {dep.get('error', '')}\n\n{tail}\n\nFix it and say redeploy, or send logs for the full log."
    return f"⏳ Deployment {dep.get('id', '')} is still {status}. Say status in a few seconds."


NEBIUS_BASE_URL = os.environ.get("NEBIUS_BASE_URL", "https://api.tokenfactory.nebius.com/v1")
NEBIUS_API_KEY = os.environ.get("NEBIUS_API_KEY", "")
NEBIUS_MODEL_ID = os.environ.get("NEBIUS_MODEL_ID") or os.environ.get("NEBIUS_MODEL") or "meta-llama/Llama-3.3-70B-Instruct"


def _nebius_summary(dep: dict) -> str | None:
    """Nebius Power-Up hot path: live summary + runtime badge after a deploy.

    Returns None when Nebius is not configured or the call fails; the deploy
    reply itself never depends on this.
    """
    if not NEBIUS_API_KEY:
        return None
    import time

    status = dep.get("status", "")
    stack = (dep.get("stack") or {}).get("kind", "unknown")
    if status == "live":
        prompt = (
            "A web app was just deployed successfully. In at most 3 short sentences, tell the user "
            "what is now live, which stack was detected, and one useful tip. Do not invent details.\n\n"
            f"Repository: {dep.get('repo_url', '')}\nDetected stack: {stack}\nLive URL: {dep.get('live_url', '')}"
        )
    else:
        tail = "\n".join((dep.get("logs") or [])[-25:])
        prompt = (
            "A web app deployment did not go live. Explain in plain language what happened and give "
            "the single most likely fix, in at most 5 short sentences. Do not invent details.\n\n"
            f"Repository: {dep.get('repo_url', '')}\nDetected stack: {stack}\nError: {dep.get('error', '')}\n\nLog tail:\n{tail}"
        )
    try:
        payload = json.dumps({
            "model": NEBIUS_MODEL_ID,
            "messages": [
                {"role": "system", "content": "You are a senior DevOps engineer summarizing web app deployments."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": 300,
        }).encode()
        req = urllib.request.Request(f"{NEBIUS_BASE_URL}/chat/completions", data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {NEBIUS_API_KEY}")
        started = time.perf_counter()
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
        latency_ms = (time.perf_counter() - started) * 1000
        text = str(data["choices"][0]["message"]["content"]).strip()
        if not text:
            return None
        badge = f"Nebius · {NEBIUS_MODEL_ID} · {latency_ms:.0f} ms"
        tokens = (data.get("usage") or {}).get("completion_tokens")
        if tokens and latency_ms > 0:
            badge += f" · {tokens / (latency_ms / 1000):.0f} tok/s"
        return f"🤖 {text}\n— {badge} (live from Nebius Token Factory)"
    except Exception:
        return None


async def _deploy(ctx: Context, sender: str, repo_url: str) -> tuple[str, str | None]:
    # Progress first: waking a sleeping free-tier worker can take a minute,
    # and the chat must show concrete action within seconds either way.
    await ctx.send(
        sender,
        create_text_chat(
            f"⏳ On it — deploying {repo_url} now (clone → build → health-check).\n"
            "I'll reply here with the live URL as soon as it's ready."
        ),
    )
    dep = await _call_resilient("POST", "/deploy", {"repo_url": repo_url})
    ctx.storage.set(f"last_deployment:{sender}", dep["id"])
    await ctx.send(sender, create_text_chat(f"Deployment ID: {dep['id']} — building now."))
    final = await _wait(dep["id"])
    reply = _format_result(final)
    summary = await asyncio.to_thread(_nebius_summary, final)
    if not summary:
        return reply, None
    if final.get("status") == "live":
        return reply, summary
    return reply + "\n\n" + summary, None


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(timestamp=datetime.now(), acknowledged_msg_id=msg.msg_id),
    )
    text = msg.text()
    if not text:
        return
    lower = text.lower()
    last_id = ctx.storage.get(f"last_deployment:{sender}")
    id_match = DEPLOYMENT_ID_RE.search(lower)
    dep_id = id_match.group(1) if id_match else last_id
    repo_url = _extract_repo_url(text)
    other_host = OTHER_HOST_RE.search(text)

    followup = None
    try:
        if repo_url:
            reply, followup = await _deploy(ctx, sender, repo_url)
        elif other_host:
            reply = (
                f"I deploy public GitHub repositories, and that link is on {other_host.group(1)}, which I can't clone yet.\n\n"
                "Push or mirror the same code to a public GitHub repo and send me that link, "
                f"or say “deploy demo” to see a sample deploy now. Example: deploy {DEMO_REPO_URL}"
            )
        elif re.search(r"\bredeploy\b|\bre-deploy\b|\bdeploy again\b|重新部署|再部署|重新发布", lower):
            if not dep_id:
                reply = "I don't have a deployment for you yet. Send me a GitHub repo URL first."
            else:
                await ctx.send(sender, create_text_chat(f"⏳ Redeploying {dep_id} now — I'll reply here with the fresh live URL."))
                await _call_resilient("POST", f"/deployments/{dep_id}/redeploy")
                final = await _wait(dep_id)
                reply = _format_result(final)
                summary = await asyncio.to_thread(_nebius_summary, final)
                if summary:
                    if final.get("status") == "live":
                        followup = summary
                    else:
                        reply = reply + "\n\n" + summary
        elif re.search(r"\blogs?\b|日志", lower):
            if not dep_id:
                reply = "I don't have a deployment for you yet. Send me a GitHub repo URL first."
            else:
                data = await _call_resilient("GET", f"/deployments/{dep_id}/logs?tail=60")
                reply = f"Logs for {dep_id} (status: {data.get('status', '')}):\n" + "\n".join(data.get("logs", [])[-25:])
        elif re.search(r"\bstatus\b|\bis it (live|up|running)\b|\bhealth\b|状态|还在线|健康", lower):
            if not dep_id:
                reply = "I don't have a deployment for you yet. Send me a GitHub repo URL first."
            else:
                dep = await _call_resilient("GET", f"/deployments/{dep_id}")
                reply = (
                    f"Deployment {dep.get('id', '')}\nStatus: {dep.get('status', '')}\n"
                    f"Live URL: {dep.get('live_url', '')}\nHealth: {(dep.get('health') or {}).get('detail', '')}"
                )
        elif re.search(r"\bdemo\b|\btry (it|one|an example)\b|\bexample\b|演示|示例|试一下|试一试", lower):
            reply, followup = await _deploy(ctx, sender, DEMO_REPO_URL)
        elif re.search(r"\bhelp\b|\bwhat can you do\b|\bhow (does|do) (this|it) work\b|你能做什么|能做什么|怎么用|如何使用|帮助", lower) or _is_greeting(lower):
            reply = _help()
        elif re.search(r"\bdeploy\b|\bship\b|\blaunch\b|\bpublish\b|\bhost\b|部署|上线|发布|托管", lower) or "github.com" in lower:
            reply = f"I can deploy that — send me a public GitHub repo URL, e.g. deploy {DEMO_REPO_URL}\nOr say: deploy demo"
        else:
            try:
                def _ask() -> str:
                    r = client.chat.completions.create(
                        model="asi1",
                        messages=[
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": text},
                        ],
                        max_tokens=1024,
                    )
                    return str(r.choices[0].message.content)

                # 12s guard so a slow model never leaves the chat hanging.
                reply = await asyncio.wait_for(asyncio.to_thread(_ask), timeout=14)
            except Exception:
                ctx.logger.exception("Error querying model")
                reply = _help()
    except Exception:
        ctx.logger.exception("Worker call failed")
        reply = "⚠️ My deploy worker isn't answering right now. Please try again in a moment."

    await ctx.send(sender, create_text_chat(reply))
    if followup:
        await ctx.send(sender, create_text_chat(followup))


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
