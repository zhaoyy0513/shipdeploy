"""ShipDeploy — an ASI:One agent you hire in chat to deploy your web app.

Job statement: "I pay this agent to deploy my web app and give me a live URL."

The agent speaks the Agent Chat Protocol (AgentChatProtocol 0.3.0) so ASI:One
can discover and hire it. The actual deployment work is done by the ShipDeploy
worker (../worker/worker.py) running on a Linux host; this agent calls it,
waits for the result, and replies in chat with the live URL, health check,
and follow-up commands (status / logs / redeploy).

Core deploys are deterministic and never depend on an LLM. If ASI1_API_KEY is
set, free-form questions are answered by ASI:One with a ShipDeploy system
prompt; otherwise the agent replies with its help text.

Run locally (mailbox mode, discoverable on ASI:One):

    cp ../.env.example ../.env   # fill in ASI1_API_KEY, AGENT_SEED_PHRASE, DEPLOY_WORKER_URL
    pip install -r requirements.txt
    python agent.py

Then open the Agent Inspector URL from the logs, connect the mailbox, and
use "Chat with Agent" on Agentverse. See ../docs/AGENTVERSE_SETUP.md.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from dotenv import load_dotenv
from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

import asyncio

import deploy_client
from deploy_client import WorkerError
from explainer import explain_deployment
from parsing import (
    EXAMPLE_REPO,
    format_deploy_result,
    format_help,
    format_logs,
    format_need_repo,
    format_no_deployment,
    format_status,
    format_unsupported_host,
    parse_command,
)

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv()

AGENT_SEED = os.getenv("AGENT_SEED_PHRASE", "")
ASI1_API_KEY = os.getenv("ASI1_API_KEY", "")
DEMO_REPO_URL = os.getenv("DEMO_REPO_URL", EXAMPLE_REPO)
AGENT_PORT = int(os.getenv("SHIPDEPLOY_AGENT_PORT", "8001"))

if not AGENT_SEED:
    raise RuntimeError(
        "AGENT_SEED_PHRASE is not set. Generate a long random phrase, put it in "
        "../.env as AGENT_SEED_PHRASE, and never commit it to git. The seed "
        "defines your agent's permanent address."
    )

agent = Agent(
    name="shipdeploy",
    seed=AGENT_SEED,
    port=AGENT_PORT,
    mailbox=True,
    publish_agent_details=True,
)

protocol = Protocol(spec=chat_protocol_spec)

SYSTEM_PROMPT = (
    "You are ShipDeploy, an agent people hire in chat to deploy web apps. "
    "You deploy public GitHub repositories (static sites, Node apps, Python apps, "
    "Dockerfile apps) and return a live URL with a health check. Users can then ask "
    "for status, logs, or redeploy. Answer deployment questions helpfully and briefly. "
    "Encourage the user to send a GitHub repo URL so you can deploy it. "
    "Never claim a deployment succeeded unless a tool result says so. "
    "If asked about anything unrelated to deploying or hosting web apps, politely "
    "steer back to deployment."
)


def create_text_chat(text: str, end_session: bool = False) -> ChatMessage:
    content = [TextContent(type="text", text=text)]
    if end_session:
        content.append(EndSessionContent(type="end-session"))
    return ChatMessage(timestamp=datetime.now(timezone.utc), msg_id=uuid4(), content=content)


def _message_text(msg: ChatMessage) -> str:
    text = ""
    for item in msg.content:
        if isinstance(item, TextContent):
            text += item.text
    return text.strip()


LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "12"))


def _llm_call(text: str) -> str:
    from openai import OpenAI

    client = OpenAI(base_url="https://api.asi1.ai/v1", api_key=ASI1_API_KEY, timeout=LLM_TIMEOUT_S)
    r = client.chat.completions.create(
        model="asi1",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        max_tokens=1024,
    )
    return str(r.choices[0].message.content)


async def _llm_reply(ctx: Context, text: str) -> str:
    if not ASI1_API_KEY:
        return format_help(DEMO_REPO_URL)
    try:
        # Guarded so a slow model can never leave the chat hanging:
        # fall back to the deterministic help reply after LLM_TIMEOUT_S.
        return await asyncio.wait_for(asyncio.to_thread(_llm_call, text), timeout=LLM_TIMEOUT_S + 2)
    except Exception as err:
        ctx.logger.exception("Error querying ASI:One model: %s", err)
        return format_help(DEMO_REPO_URL)


async def _result_with_explanation(final: dict) -> tuple[str, str | None]:
    """Return (main reply, optional Nebius follow-up message).

    On failure the Nebius explanation is appended to the main reply. On
    success the live URL goes out first and the Nebius summary follows as
    a second message, so the core result is never delayed by the model.
    """
    reply = format_deploy_result(final)
    explanation = await asyncio.to_thread(explain_deployment, final)
    if not explanation:
        return reply, None
    if final.get("status") == "live":
        return reply, explanation.strip()
    return reply + explanation, None


async def _deploy_and_reply(ctx: Context, sender: str, repo_url: str) -> tuple[str, str | None]:
    # Progress first: waking a sleeping free-tier worker can take a minute,
    # and the chat must show concrete action within seconds either way.
    await ctx.send(
        sender,
        create_text_chat(
            f"⏳ On it — deploying {repo_url} now (clone → build → health-check).\n"
            "I'll reply here with the live URL as soon as it's ready. You can say “status” anytime."
        ),
    )
    dep = await deploy_client.start_deploy(repo_url)
    dep_id = dep["id"]
    ctx.storage.set(f"last_deployment:{sender}", dep_id)
    ctx.logger.info("Deploy started: %s (%s)", dep_id, repo_url)
    await ctx.send(sender, create_text_chat(f"Deployment ID: {dep_id} — building now."))
    final = await deploy_client.wait_for_deployment(dep_id)
    ctx.logger.info("Deploy finished: %s status=%s", dep_id, final.get("status"))
    return await _result_with_explanation(final)


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    text = _message_text(msg)
    if not text:
        return

    command = parse_command(text)
    ctx.logger.info("Command from %s: %s (%s)", sender, command.kind, text[:120])
    last_id = ctx.storage.get(f"last_deployment:{sender}")

    followup = None
    try:
        if command.kind == "deploy":
            if not command.repo_url:
                reply = format_need_repo()
            else:
                reply, followup = await _deploy_and_reply(ctx, sender, command.repo_url)
        elif command.kind == "demo":
            reply, followup = await _deploy_and_reply(ctx, sender, DEMO_REPO_URL)
        elif command.kind == "status":
            dep_id = command.deployment_id or last_id
            if not dep_id:
                reply = format_no_deployment()
            else:
                reply = format_status(await deploy_client.get_deployment(dep_id))
        elif command.kind == "logs":
            dep_id = command.deployment_id or last_id
            if not dep_id:
                reply = format_no_deployment()
            else:
                data = await deploy_client.get_logs(dep_id)
                reply = format_logs(dep_id, data.get("logs", []), data.get("status", ""))
        elif command.kind == "redeploy":
            dep_id = command.deployment_id or last_id
            if not dep_id:
                reply = format_no_deployment()
            else:
                await ctx.send(
                    sender,
                    create_text_chat(f"⏳ Redeploying {dep_id} now — I'll reply here with the fresh live URL."),
                )
                await deploy_client.redeploy(dep_id)
                ctx.storage.set(f"last_deployment:{sender}", dep_id)
                final = await deploy_client.wait_for_deployment(dep_id)
                reply, followup = await _result_with_explanation(final)
        elif command.kind == "unsupported_host":
            reply = format_unsupported_host(command.host or "another host")
        elif command.kind == "help":
            reply = format_help(DEMO_REPO_URL)
        else:  # chat
            reply = await _llm_reply(ctx, text)
    except WorkerError as err:
        ctx.logger.exception("Worker error: %s", err)
        reply = (
            "⚠️ My deploy worker isn't answering right now, so I can't run that deployment yet. "
            "Please try again in a moment — or send “status” and I'll check again."
        )
    except Exception as err:
        ctx.logger.exception("Unexpected error: %s", err)
        reply = "⚠️ Something went wrong on my side. Please try again, or say “help” to see what I can do."

    await ctx.send(sender, create_text_chat(reply))
    if followup:
        await ctx.send(sender, create_text_chat(followup))


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info("Acknowledgement from %s for %s", sender, msg.acknowledged_msg_id)


agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
