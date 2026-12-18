# 本地跑 worker + 公网隧道（不用绑卡，今天就能让 agent 真部署）

适用场景：云托管的绑卡决定还没做，但想今天就把 agent 端到端打通——
真部署、录演示视频、请朋友试用攒真实用户证据。

## 你要做的（约 3 分钟）

1. 解压最新的 `shipdeploy.zip`，进目录。
2. 运行一条命令（需要 Python 3.10+；部署 Node 应用还需要 Node.js）：

   ```bash
   python run_local.py
   ```

   Windows 上如果 `python` 不行，用 `py run_local.py`。
3. 脚本会自动：建环境装依赖 → 生成 worker 密钥 → 起 worker → 下载
   cloudflared 开公网隧道 → 用公开仓库真部署自测 → 打印两个值。
4. 把打印的两个值粘贴到 Agentverse 的 hosted agent 代码里
   （`hosted_agent.py` 顶部的 `DEPLOY_WORKER_URL` 和 `WORKER_API_KEY`），
   保存并重启 agent。
5. 打开 https://asi1.ai/ai/shipdeploy ，发 `deploy demo`，应该能拿到
   一个能打开的 live URL。拿到后把截图发给 Muse，接着录演示、攒证据。

## 注意事项

- **保持脚本窗口开着**：隧道 URL 在进程活着期间不变；关掉窗口或电脑
  休眠，agent 部署就会失败。评审周建议插电、关休眠。
- 脚本生成的密钥在 `.shipdeploy-local.json`，已加进 `.gitignore`，
  不要提交到 GitHub。
- 如果隧道开不出来（公司网络拦），先跑 `python run_local.py --no-tunnel`
  验证本地部署，再换个网络重试隧道。
- 之后决定上云（Luxor 或 Google）时，worker 代码不用改：把云机器的
  公开 URL 换进 `DEPLOY_WORKER_URL` 重启 agent 即可，本地这套随时可停。

## 顺手并行做：推 GitHub

```bash
git init && git add -A && git commit -m "ShipDeploy: ASI:One deployment agent"
# 在 GitHub 新建公开仓库 shipdeploy 后：
git remote add origin https://github.com/<你的用户名>/shipdeploy.git
git push -u origin main
```

推完把仓库链接发给 Muse，提交表里要用。
