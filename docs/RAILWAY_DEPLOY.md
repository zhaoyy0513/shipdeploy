# ShipDeploy worker 上 Railway（免绑卡，12-17 晚核实版）

## 为什么是 Railway（今晚刚查的官方文档）

- 新账号自动进入 **30 天 Trial**：一次性 **$5 用量额度，不需要信用卡**，试用期**服务不休眠**（官方 Free Plan 文档，2026-12-17 复核：docs.railway.com/pricing/free-plan）。
- Trial 资源：每服务最高 **1 GB RAM（所有 replica 合计）、共享 vCPU**；12-18 晨复核 Railway 官方支持答复：**单个 replica 实际封顶 0.5 GB**，所以单 replica 部署要按 512 MB 设计。worker 的 Dockerfile 已按此收紧（Node heap 上限 320 MB、最多 2 个常驻 server、构建串行），静态站和中小 Node 项目在此限内；比 Render 免费版（0.1 CPU / 512 MB、15 分钟休眠）更适合跑 npm 构建。
- $5 够不够：官方单价 RAM $10/GB·月、CPU $20/vCPU·月、流量 $0.05/GB。worker 空闲约 150 MB RAM、CPU 接近 0，月均约 $2；构建是分钟级消耗。评审两周内远花不完 $5。**额度花完或 30 天到期服务会停，不会产生账单**（没绑卡，无从扣款）；到期前切到 Free plan（每月续 $5、会休眠）即可，agent 已加冷启动唤醒逻辑，仓库里有 keepalive workflow 兜底。
- 唯一不确定项：**Full Trial 需要 GitHub 账号验证**（按账号年龄/活跃度自动判定）。未验证是 Limited Trial，出站网络受限——worker 需要出站访问 github.com / codeload.github.com / npm registry。12-18 晨复核：可先到 **railway.com/verify** 做验证升 Full Trial。所以上线顺序改成「先验证、再部署」：登录后先看 verify 结果，Full 就走 Railway；Limited 且验证过不去，就**跳过 Railway 直接切 Render**（Render 免费版出站只拦 SMTP 端口 25/465/587，HTTPS 克隆和 npm 不受限，代价是 15 分钟休眠、唤醒约 1 分钟，agent 已有唤醒逻辑），省掉一次注定失败的部署测试。本地隧道是最终兜底。

## 部署步骤（约 15 分钟，Muse 陪跑，你只做登录批准）

前提：GitHub 公开仓库已推送（明天 runbook 第 1 步；仓库本来就要公开给评委看）。

1. 打开 railway.com → **Login with GitHub**（用你推仓库的同一个 GitHub 账号，顺带完成验证）。手机/邮箱批准你来点。
2. **先验证（2 分钟，决定走哪条路）**：打开 railway.com/verify 看是 Full Trial 还是 Limited Trial。Full → 继续第 3 步；Limited 且验证过不去 → 直接跳到下面 Render 备选，不浪费时间部署 Railway。
3. **New Project → Deploy from GitHub repo** → 选 `shipdeploy` 仓库。
4. 服务设置 **Root Directory** 填 `worker`（仓库里已有 `worker/railway.toml` 和 Dockerfile，构建方式自动识别）。
5. **Variables** 加一条：`WORKER_API_KEY` = 一串随机值（Muse 现场生成给你粘贴，或本地跑 `python -c "import secrets; print(secrets.token_urlsafe(24))"`）。
6. **Settings → Networking → Generate Domain**，得到 `https://shipdeploy-worker-xxxx.up.railway.app`。`PUBLIC_BASE_URL` 不用填，worker 会从 Railway 注入的域名自动生成 live URL。
7. 等部署完成（Dockerfile 要装 Node，首次约 3–6 分钟），打开 `https://<域名>/health` 应返回 `{"ok": true, ...}`。
8. **出站实测**（验证 Full/Limited Trial 的关键一步）：
   ```bash
   curl -X POST https://<域名>/deploy -H "Content-Type: application/json" -H "X-API-Key: <你的key>" -d '{"repo_url":"https://github.com/mdn/beginner-html-site-styled"}'
   curl https://<域名>/deployments/<返回的id>
   ```
   状态变 `live` 且 live_url 能打开 = Railway 路通了。若 clone 和 zip 兜底都失败（日志里有记录），切 Render。
9. 把域名和 key 交给 Muse：填进 Agentverse 的 ShipDeploy hosted agent（`DEPLOY_WORKER_URL` / `WORKER_API_KEY`，并换上12-17 晚更新的 hosted_agent.py——它先发进度回复、能唤醒休眠 worker），重启 agent，在 ASI:One 实测 `deploy demo` 拿到 live URL。
10. 在 GitHub 仓库 Settings → Secrets and variables → Actions → Variables 加 `WORKER_URL=https://<域名>`，启用 keepalive workflow（每 5 分钟 ping /health）。Trial 期不需要，但切 Free plan 后靠它防休眠。

## 备选：Render（Railway 出站被拦时）

仓库根目录已有 `render.yaml`。Render → New → Blueprint → 选同一仓库，`WORKER_API_KEY` 自动生成，部署后域名形如 `https://shipdeploy-worker.onrender.com`，其余测试同上。Render 免费版 512 MB / 0.1 CPU、15 分钟休眠、唤醒约 1 分钟——agent 的唤醒逻辑（/health 长超时重试 + 进度先行）就是为它准备的；keepalive workflow 同样适用。Node 构建在 Render 上会明显更慢，大仓库可能超时，静态站和中小 Node 项目没问题。

最终兜底仍是本地 `run_local.py` + Cloudflare 隧道（已实测），代价是评审期间你的电脑要开着。

## 诚实边界

- Railway/Render 都没有 Docker daemon：Python 和 Dockerfile 类仓库会返回 `plan_ready`（部署包 + Dockerfile），不是 live URL。静态站、Node 静态构建、Node server 三类真部署（demo 仓库是静态站，评委主路径没问题）。
- 磁盘是临时的：服务重启后旧部署记录会丢，重新部署即可；静态站文件同理。评审是现场部署、现场打开，不受影响。
- Node server 部署常驻占内存：worker 已限制最多 2 个常驻 server（12-18 按 0.5 GB/replica 收紧）、构建串行（1 个），超限停最旧的并给出 redeploy 提示，避免小内存主机被 OOM 拖死。
- 这条路解决的是 Fetch.ai Main 的 worker 在线问题；**Luxor Power-Up 的 proof 仍需真实 Luxor Sandbox 执行**，绑卡与否 12-19 前单独决定，不受影响。
