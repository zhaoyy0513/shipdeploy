"""Local test client: talk to your ShipDeploy agent without ASI:One.

Usage:
    # Terminal 1: python agent.py   (copy the agent1q... address from its logs)
    # Terminal 2:
    AI_AGENT_ADDRESS=agent1q... TEST_MESSAGE="deploy demo" python test_client.py

TEST_MESSAGE defaults to "help". Try "deploy demo", then run again with
TEST_MESSAGE="status" (the client seed is fixed, so the agent remembers your
last deployment), then TEST_MESSAGE="logs".
"""

import os

from dotenv import load_dotenv
from uagents import Agent, Context
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, TextContent

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv()

AI_AGENT_ADDRESS = os.getenv("AI_AGENT_ADDRESS", "")
TEST_MESSAGE = os.getenv("TEST_MESSAGE", "help")

agent = Agent(
    name="shipdeploy-test-client",
    seed="shipdeploy-test-client-seed-phrase-change-me",
    port=8002,
    endpoint=["http://127.0.0.1:8002/submit"],
)


@agent.on_event("startup")
async def send_message(ctx: Context):
    if not AI_AGENT_ADDRESS.startswith("agent"):
        ctx.logger.error("Set AI_AGENT_ADDRESS to the agent1q... address from agent.py startup logs")
        return
    ctx.logger.info("Sending to %s: %s", AI_AGENT_ADDRESS, TEST_MESSAGE)
    await ctx.send(
        AI_AGENT_ADDRESS,
        ChatMessage(content=[TextContent(type="text", text=TEST_MESSAGE)]),
    )


@agent.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info("Acknowledged by %s", sender)


@agent.on_message(ChatMessage)
async def handle_reply(ctx: Context, sender: str, msg: ChatMessage):
    text = ""
    for item in msg.content:
        if isinstance(item, TextContent):
            text += item.text
    print("\n===== ShipDeploy reply =====\n")
    print(text)
    print("\n============================\n")


if __name__ == "__main__":
    agent.run()
