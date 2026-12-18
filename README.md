# ShipDeploy

**Hire this agent in ASI:One chat to deploy your web app from GitHub and get a live URL back.**

Job statement: *I pay this agent to deploy my web app and give me a live URL.*

ShipDeploy is an [ASI:One](https://asi1.ai) agent built for the Fetch.ai
"Get your agent hired" challenge at Merry Shipmas. You talk to it in chat,
send it a public GitHub repository, and it does the deployment job end to end:
clone → detect the stack → build → publish → health-check → reply with a live
URL. Then you can ask it for `status`, `logs`, or `redeploy` in the same chat.

## What it can deploy

| Repo type | How ShipDeploy handles it |
|---|---|
| Static site (`index.html`) | Published immediately at a live URL |
| Node app with a `build` script (Vite, React, Vue…) | `npm install` + `npm run build`, output served live |
| Node server (`start` script, Express, Next…) | Started and proxied at a live URL (Docker when available) |
| Python app (FastAPI / Flask / Django) | Run in Docker when available; otherwise a ready Dockerfile + plan |
| Repo with a `Dockerfile` | Built and run in Docker when available |

Failed deploys are honest: you get the reason and the tail of the build log.
When a Nebius Token Factory API key is configured, an open-weight model on
Nebius (`https://api.tokenfactory.nebius.com/v1`, model from `NEBIUS_MODEL_ID`)
summarizes **every** deployment in the chat — what went live on success, the
likely fix on failure — with a live runtime badge showing the real model,
measured latency, and tokens/sec from the API's token usage. The deploy
result itself is sent first and never waits on the model.

## Architecture

```
User ──chat──▶ ASI:One ──Agent Chat Protocol──▶ ShipDeploy agent (uAgents)
                                                      │ HTTP
                                                      ▼
                                            ShipDeploy worker (FastAPI)
                                            on a Linux host (Luxor VM)
                                                      │
                                            clone · detect · build
                                            serve /apps/<id>/ · health-check
                                                      │
User ◀── live URL ────────────────────────────────────┘
```

- **Agent** (`agent/`): a [uAgents](https://github.com/fetchai/uAgents) agent
  speaking the Agent Chat Protocol (`AgentChatProtocol 0.3.0`), discoverable
  and hirable on ASI:One via Agentverse. Core deploys are deterministic and
  never depend on an LLM; ASI:One answers free-form deployment questions when
  an API key is set.
- **Worker** (`worker/`): a FastAPI service that does the real deployment
  work on a Linux computer and serves every deployed app at
  `/apps/<deployment-id>/`. Only public `github.com` repositories are
  accepted; repo code runs with a scrubbed environment (no inherited
  secrets), clone/build timeouts, and size limits.

## Quickstart (local development)

Fastest path — worker + public tunnel + self-test in one command
(no cloud account needed):

```bash
python run_local.py
```

It prints the `DEPLOY_WORKER_URL` and `WORKER_API_KEY` to paste into the
Agentverse hosted agent. Details: [docs/LOCAL_WORKER.md](docs/LOCAL_WORKER.md).

Manual setup below. Prerequisites: Python 3.10+, Node 20+, git.

```bash
cp .env.example .env        # fill in ASI1_API_KEY and AGENT_SEED_PHRASE
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Terminal 1 — the deploy worker
cd worker && uvicorn worker:app --host 0.0.0.0 --port 8000

# Terminal 2 — the agent
cd agent && python agent.py
```

Then open the Agent Inspector URL from the agent logs, connect the mailbox,
and use **Chat with Agent** on Agentverse. Full production setup (Luxor VM,
public URL, Agentverse profile, judge testing) is in
[docs/AGENTVERSE_SETUP.md](docs/AGENTVERSE_SETUP.md).

No Agentverse account yet? Test the agent locally with the bundled client:

```bash
AI_AGENT_ADDRESS=agent1q... TEST_MESSAGE="deploy demo" python agent/test_client.py
```

## Example conversation

> **You:** deploy https://github.com/mdn/beginner-html-site-styled
>
> **ShipDeploy:** ✅ Deployed! Your app is live:
> https://deploy.example.com/apps/mdn-beginner-html-site-styled-1799eb/
> Health check: PASS ✅ — say `status`, `logs`, or `redeploy` anytime.

## Tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -q
```

The suite covers GitHub URL validation, stack detection, Dockerfile
generation, static/Node deployments end to end through the worker API
(including the live-URL proxy and path-traversal guard), chat command
parsing, reply formatting, and the Nebius explainer configuration.

## Project layout

```
agent/    ASI:One agent (agent.py), Agentverse hosted variant, parsing, explainer
worker/   FastAPI deploy worker + deploy engine + Dockerfile
examples/ hello-static — a sample site you can deploy as a demo
tests/    pytest suite
docs/     Agentverse setup, demo video script, submission checklist
```

## 快速开始（中文）

ShipDeploy 是一个可以在 ASI:One 聊天里被“雇佣”的部署 agent：把 GitHub 仓库链接发给它，
它会克隆代码、识别技术栈、构建、发布，并回你一个可以打开的线上 URL，之后还能在聊天里查
状态、看日志、重新部署。

本地跑起来只需要三步：复制 `.env.example` 为 `.env` 并填好 ASI:One API key 和 agent
seed；装好依赖后在一个终端启动 worker（`cd worker && uvicorn worker:app --port 8000`），
在另一个终端启动 agent（`cd agent && python agent.py`）；然后打开 agent 日志里的
Agent Inspector 链接连接 mailbox，就能在 Agentverse 里点 “Chat with Agent” 测试了。
生产部署（Luxor Linux 机器、公开 URL、Agentverse 资料优化、评委测试清单）见
[docs/AGENTVERSE_SETUP.md](docs/AGENTVERSE_SETUP.md)。

## License

MIT
