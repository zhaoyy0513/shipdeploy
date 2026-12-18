"""Nebius open-model deployment summaries (the Nebius Power-Up hot path).

When NEBIUS_API_KEY is set, ShipDeploy calls an open-weight model on Nebius
Token Factory after every deployment and appends a short plain-language
summary to the chat reply:

- live deploy   -> what was deployed, which stack, one useful tip
- failed deploy -> what went wrong and the single most likely fix
- plan_ready    -> what the generated deployment plan does

Every summary carries a live runtime badge with the real model name, the
measured latency in milliseconds, and tokens/sec computed from the API's
reported token usage — never hardcoded numbers. This is the user-facing
hot path the Nebius Power-Up is judged on: reviewers trigger a deploy and
see the badge come back from a real completion.

The deployment itself stays deterministic and never depends on this module.
Without a key (or if the call fails or times out), every function returns
None and the agent simply sends its standard reply.

Configuration (server-side env only, never commit the key):
    NEBIUS_API_KEY   Token Factory API key (https://dev.nebius.com/token-factory)
    NEBIUS_MODEL_ID  an active model ID from the live Token Factory catalog
    NEBIUS_BASE_URL  defaults to https://api.tokenfactory.nebius.com/v1
"""

from __future__ import annotations

import os
import time
from typing import Optional

DEFAULT_BASE_URL = "https://api.tokenfactory.nebius.com/v1"
DEFAULT_MODEL = "meta-llama/Llama-3.3-70B-Instruct"
CALL_TIMEOUT_S = float(os.getenv("NEBIUS_TIMEOUT_S", "10"))


def nebius_config() -> Optional[tuple[str, str, str]]:
    """Return (base_url, api_key, model) or None when Nebius is not configured."""
    api_key = os.getenv("NEBIUS_API_KEY", "")
    if not api_key:
        return None
    base_url = os.getenv("NEBIUS_BASE_URL", DEFAULT_BASE_URL)
    model = os.getenv("NEBIUS_MODEL_ID") or os.getenv("NEBIUS_MODEL") or DEFAULT_MODEL
    return (base_url, api_key, model)


def build_deployment_prompt(dep: dict) -> str:
    status = dep.get("status", "")
    stack = (dep.get("stack") or {}).get("kind", "unknown")
    if status == "live":
        return (
            "A web app was just deployed successfully. In at most 3 short sentences, "
            "tell the user what is now live, which stack was detected, and one useful "
            "tip for their next deploy. Do not invent details that are not given.\n\n"
            f"Repository: {dep.get('repo_url', '')}\n"
            f"Detected stack: {stack}\n"
            f"Live URL: {dep.get('live_url', '')}\n"
            f"Health check passed: {(dep.get('health') or {}).get('ok')}"
        )
    if status == "plan_ready":
        return (
            "A deployment plan was generated but not yet run. In at most 3 short "
            "sentences, explain what the plan will do once the worker host runs it. "
            "Do not invent details that are not given.\n\n"
            f"Repository: {dep.get('repo_url', '')}\n"
            f"Detected stack: {stack}\n"
            f"Plan: {dep.get('plan', '')}"
        )
    logs = dep.get("logs") or []
    tail = "\n".join(logs[-25:])
    return (
        "A web app deployment failed. Explain in plain language what went wrong "
        "and give the single most likely fix, in at most 5 short sentences. "
        "Do not invent details that are not in the log.\n\n"
        f"Repository: {dep.get('repo_url', '')}\n"
        f"Detected stack: {stack}\n"
        f"Error summary: {dep.get('error', '')}\n\n"
        f"Build log (tail):\n{tail}"
    )


# Backwards-compatible name used by earlier code and tests.
def build_failure_prompt(dep: dict) -> str:
    return build_deployment_prompt(dep)


def format_badge(model: str, latency_ms: float, completion_tokens: Optional[int] = None) -> str:
    """Live runtime badge from real measurements only."""
    badge = f"Nebius · {model} · {latency_ms:.0f} ms"
    if completion_tokens and latency_ms > 0:
        badge += f" · {completion_tokens / (latency_ms / 1000):.0f} tok/s"
    return badge


def format_explanation(text: str, model: str = DEFAULT_MODEL, badge: Optional[str] = None) -> str:
    badge_line = badge or f"Nebius · {model}"
    return f"\n\n🤖 {text.strip()}\n— {badge_line} (live from Nebius Token Factory)"


def explain_deployment(dep: dict) -> Optional[str]:
    """Ask the Nebius open model to summarize a deployment.

    Returns the formatted summary block (with live badge), or None when
    Nebius is not configured or the call fails for any reason.
    """
    config = nebius_config()
    if config is None:
        return None
    base_url, api_key, model = config
    try:
        from openai import OpenAI

        client = OpenAI(base_url=base_url, api_key=api_key, timeout=CALL_TIMEOUT_S)
        started = time.perf_counter()
        r = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a senior DevOps engineer summarizing web app deployments for a developer.",
                },
                {"role": "user", "content": build_deployment_prompt(dep)},
            ],
            max_tokens=300,
        )
        latency_ms = (time.perf_counter() - started) * 1000
        text = str(r.choices[0].message.content or "").strip()
        if not text:
            return None
        usage = getattr(r, "usage", None)
        completion_tokens = getattr(usage, "completion_tokens", None) if usage else None
        badge = format_badge(model, latency_ms, completion_tokens)
        return format_explanation(text, model, badge)
    except Exception:
        return None


# Backwards-compatible name used by earlier code and tests.
def explain_failure(dep: dict) -> Optional[str]:
    return explain_deployment(dep)
