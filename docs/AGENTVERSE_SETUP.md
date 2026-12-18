# ShipDeploy 上线指南：从本地代码到 ASI:One 里能被雇佣的 agent

目标：评委在 ASI:One 里像陌生人一样打开你的 agent，发第一句话就能完成一次部署，
拿到能打开的 URL。这份指南按顺序做完即可。预计总耗时 1–2 小时（不含等 Luxor 开通）。

架构提醒：**agent 负责聊天，worker 负责真干活**。两者都要在线：
- worker 跑在 Luxor 的 Linux 机器上（Luxor Power-Up 的故事正好成立），有公开 URL；
- agent 跑在同一台机器上用 mailbox 连接 Agentverse（推荐），或用 Agentverse 的
  Hosted Agent（备选，见文末）。

---

## 第 0 步：准备账号和密钥（10 分钟）

1. **ASI:One API key**：打开 https://asi1.ai/dashboard/api-keys 创建一个 key，
   这是 agent 回答自由问题时用的（核心部署不依赖它，但建议配上）。
2. **Agentverse 账号**：https://agentverse.ai 用你的邮箱注册（和 ASI:One 同一邮箱最省事）。
3. **生成 agent seed**：seed 决定 agent 的永久地址，丢了就换地址，务必保存好且不要提交到 git：
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
4. **生成 worker 共享密钥**（agent 调 worker 时用，防止陌生人直接调你的 worker）：
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

## 第 1 步：把代码推到 GitHub（10 分钟）

Nebius Power-Up 要求公开仓库，评委也会看代码，所以第一步就推：

```bash
cd shipdeploy
git init && git add -A && git commit -m "ShipDeploy: ASI:One deployment agent"
# 在 GitHub 新建公开仓库 shipdeploy 后：
git remote add origin https://github.com/<你的用户名>/shipdeploy.git
git push -u origin main
```

确认 `.env` 不在提交里（`.gitignore` 已经排除）。

## 第 2 步：在 Luxor Linux 机器上跑 worker（30 分钟）

1. 开通 Luxor workspace（luxor.ai）。注意：Merry Shipmas 的 $250 活动页
   12 月 15 日已显示 offer ended，活动 credits 不再发放；新账号标准政策是
   $100 免费 credits、免费创建 workspace。注册流程若要求加支付方式，由你
   本人决定是否继续；卡住时可用备选：本机跑 worker + Cloudflare Tunnel
   （第 3 步），评审周保持机器开机即可。
2. SSH 进机器，装基础环境：
   ```bash
   sudo apt-get update && sudo apt-get install -y git python3 python3-venv nodejs npm docker.io
   sudo systemctl enable --now docker
   ```
   装 Docker 是为了 Python/Node server 类应用能真上线（没有 Docker 时这类应用只会
   返回部署包 plan_ready）。
3. 拉代码、装依赖、写 `.env`：
   ```bash
   git clone https://github.com/<你的用户名>/shipdeploy.git && cd shipdeploy
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
   cp .env.example .env
   ```
   `.env` 里 worker 相关填：
   - `PUBLIC_BASE_URL=https://<你的公开域名或隧道地址>`（第 3 步确定）
   - `WORKER_API_KEY=<第 0 步生成的共享密钥>`
4. 启动 worker 并设为常驻（systemd 或先用 nohup 顶着，正式提交前务必常驻）：
   ```bash
   cd worker && ../.venv/bin/uvicorn worker:app --host 0.0.0.0 --port 8000
   ```
5. 自检：`curl http://127.0.0.1:8000/health` 应返回 `{"ok": true, ...}`。

## 第 3 步：给 worker 一个公开 URL（15 分钟）

评委点开的 live URL 必须是公网可达的。两种方式选一：

- **有域名（推荐，稳定）**：域名解析到 Luxor 机器，用 Caddy/Nginx 反代到
  `127.0.0.1:8000` 并开 HTTPS。`PUBLIC_BASE_URL` 填 `https://deploy.你的域名`。
- **没域名（临时）**：Cloudflare Tunnel：
  ```bash
  cloudflared tunnel --url http://localhost:8000
  ```
  把输出的 `https://xxx.trycloudflare.com` 填进 `PUBLIC_BASE_URL` 并重启 worker。
  注意临时隧道地址重启会变，正式提交前尽量换域名。

验证：浏览器打开 `PUBLIC_BASE_URL/health` 能看到 ok。

## 第 4 步：启动 agent 并连接 mailbox（15 分钟）

在同一台机器（或你自己电脑，先通再说）：

```bash
cd shipdeploy/agent
# .env 里 agent 相关填好：ASI1_API_KEY、AGENT_SEED_PHRASE、
# DEPLOY_WORKER_URL=PUBLIC_BASE_URL、WORKER_API_KEY（与 worker 一致）
../.venv/bin/python agent.py
```

日志里会出现 agent 地址（`agent1q...`）和 Agent Inspector 链接。
打开 Inspector 链接 → **Connect** → 选 **Mailbox**。连接成功后日志会出现
`Mailbox access token acquired` 和 `Manifest published successfully: AgentChatProtocol`。

> ⚠️ **索引要等 8–24 小时**：官方指南明确 Agentverse 到 ASI:One 的搜索
> 索引需要 8–24 小时。所以这一步必须在 12 月 15 日当天完成，且
> `AGENT_SEED_PHRASE` 一旦定下整周不要换——换 seed 就换地址，索引作废。
> 连接后立刻用直达链接自测：`https://asi1.ai/ai/<你的 handle>`，确认
> 能直接打开聊天、第一句有即时回复。

> agent 必须保持运行，评委才能聊到它。用 systemd/tmux/nohup 让它常驻，
> 提交周不要关机。

## 第 5 步：完善 Agentverse 资料（决定 ASI:One 能不能搜到你，15 分钟）

在 Agentverse 打开你的 agent → 编辑 Profile，按下面填（可直接抄）：

- **Name**：ShipDeploy — Deploy your app from chat
- **Handle**：@shipdeploy
- **Description**：
  > Hire ShipDeploy in chat to deploy your web app. Send a public GitHub
  > repository URL and ShipDeploy clones it, detects the stack (static site,
  > Node/Vite/React, Express/Next, Python FastAPI/Flask/Django, or
  > Dockerfile), builds it, publishes it, health-checks it, and replies with
  > a live URL. Then ask for status, logs, or redeploy in the same chat.
  > Job: I pay this agent to deploy my web app and give me a live URL.
- **Keywords**：deploy, deployment, GitHub, hosting, web app, ship, launch,
  DevOps, CI/CD, publish website, Vercel alternative
- **Example prompts**（资料页/测试里都用这几句）：
  - `deploy https://github.com/mdn/beginner-html-site-styled`
  - `deploy demo`
  - `status`
  - `logs`
  - `redeploy`
- **提交要用的两样东西先记下来**（Fetch.ai 必需 proof）：
  - 直达链接 `https://asi1.ai/ai/<handle>`（不要用泛域名 asi1.ai）
  - 一句示例 prompt：`deploy https://github.com/mdn/beginner-html-site-styled`
    （评委 30 秒检查：打开链接 → 发这句 → 20 秒内看到具体结果。agent 已
    内置即时 ack + 部署中进度回复 + 12 秒 LLM 超时兜底，构建慢也不会显得卡死）

## 第 6 步：陌生人测试（提交前必做，20 分钟）

Fetch.ai 评委会在 ASI:One 里像陌生人一样直接雇你的 agent。按这个顺序自测，
每一句都要一次成功：

1. 在 Agentverse 点 **Chat with Agent** 进入 ASI:One 聊天。
2. 第一句只发 `Hi!` → 应立刻收到自我介绍 + 示例命令（带标点的问候也要能识别）。
3. 发 `deploy demo` → 先收到「部署中」进度回复，随后收到 live URL，点开能看到页面。
4. 发 `deploy https://github.com/mdn/beginner-html-site-styled` → live URL 能打开。
5. 发 `status` → 显示 live + Health PASS。
6. 发 `logs` → 能看到构建日志。
7. 发 `redeploy` → 重新部署成功，URL 不变。
8. 换一个你自己的真实仓库再测一次（比如你的部署 app 前端仓库）。
9. 故意发一个不存在的仓库 → 应收到诚实的失败原因 + 日志，而不是假装成功。
10. 陌生人花式输入各来一次（12 月 15 日已逐个修过并写成测试）：
    `git@github.com:foo/bar.git`（SSH 链接）、
    `github.com/foo/bar/tree/main`（子路径链接）、
    `我想部署我的网站`（中文无链接 → 应引导发仓库链接）、
    一个 GitLab 链接（→ 应说明只支持 GitHub 并给出替代做法）。

任何一步失败，先看 worker 的 `/deployments/<id>/logs` 和 agent 终端日志。

## 第 7 步：（可选）Nebius Power-Up

官方评审看三样：公开仓库里有真实的 Token Factory 调用、聊天里有实时
badge（真实模型名 + 延迟 ms + tokens/sec）、Nebius 后台有真实 token 用量。
没有预付 voucher，比赛周的 token 用量自付（我们的摘要很短，用量极小）。

1. 在 https://dev.nebius.com/token-factory 创建 API key，并从实时模型
   目录里选一个**当前可用**的 model ID（不要抄已下线的 ID）。
2. `.env` 加：
   ```
   NEBIUS_API_KEY=<你的 key>
   NEBIUS_BASE_URL=https://api.tokenfactory.nebius.com/v1
   NEBIUS_MODEL_ID=<目录里的 active model ID>
   ```
3. 重启 agent。之后每次部署都会多一条 Nebius 摘要：成功时是「部署了什么」
   的总结（live URL 先发，摘要随后，不拖慢结果），失败时是通俗的失败原因
   + 修复建议；每条都带真实测量的模型/延迟/tokens-per-sec badge。
4. 自测一次 `deploy demo` 和一次故意失败的部署，确认 badge 两次都出现，
   并截图留作证据。仓库保持公开（第 1 步已满足）。

## 备选方案：Agentverse Hosted Agent

不想自己常驻 agent 进程时：Agentverse → Launch an Agent → Hosted Agent →
把 `agent/hosted_agent.py` 全部粘进 Build tab，先改文件顶部 `WORKER_URL`
为你的 worker 公开 URL（`WORKER_API_KEY` 一并填），再启动。
Hosted Agent 的 ASI1_BASE_URL / ASI1_API_KEY 由 Agentverse 自动注入，不用粘 key。
注意：Hosted Agent 调的是公网 worker，所以第 2、3 步不能省。

## 常见问题

- **ASI:One 搜不到 agent**：确认 agent 进程在跑、mailbox 已连接、Profile 的
  description/keywords 已保存；聊天时记得打开 Agents 开关。
- **401 invalid_api_key**：ASI1_API_KEY 填错或过期，去 asi1.ai/dashboard/api-keys 重新生成。
- **部署一直 building**：Node 应用首次 `npm install` 较慢（上限 5 分钟）；
  看 logs 里卡在哪一步。
- **live URL 打不开但 status 显示 live**：多半是 `PUBLIC_BASE_URL` 与实际
  公开地址不一致，改对后重启 worker 再 redeploy。
- **Python 应用只有 plan_ready**：worker 机器没装 Docker，按第 2 步装好后 redeploy。
