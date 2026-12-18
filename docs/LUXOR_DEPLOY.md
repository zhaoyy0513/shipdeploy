# ShipDeploy worker 上 Luxor：部署脚本（机器就绪后整段粘贴）

前提：Luxor Linux 机器已创建，能打开终端（SSH 或网页终端）。
代码来源二选一：GitHub 仓库已推送（推荐），或把 shipdeploy.zip 传到机器上解压。

## 1. 装基础环境

```bash
sudo apt-get update && sudo apt-get install -y git python3 python3-venv nodejs npm docker.io curl unzip
sudo systemctl enable --now docker
```

装 Docker 是为了 Python/Node server 类应用能真上线；没有 Docker 时这类应用只会返回部署包 plan_ready。

## 2. 拉代码（二选一）

```bash
# A. GitHub 已推送时：
git clone https://github.com/<你的用户名>/shipdeploy.git && cd shipdeploy

# B. 用 zip 时（先把 shipdeploy.zip 传到机器）：
unzip shipdeploy.zip && cd shipdeploy
```

## 3. 装依赖 + 生成密钥 + 写 .env

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
WORKER_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
echo "WORKER_API_KEY=$WORKER_KEY" >> .env
echo "记下这个 WORKER_API_KEY，填 agent 时要用：$WORKER_KEY"
```

`PUBLIC_BASE_URL` 先留空，第 5 步拿到公开地址后再填并重启。

## 4. 先手动启动验证

```bash
cd worker && ../.venv/bin/uvicorn worker:app --host 0.0.0.0 --port 8000
# 另一个终端：
curl http://127.0.0.1:8000/health
```

应返回 `{"ok": true, ...}`。验证通过后 Ctrl+C 停掉，改常驻。

## 5. 拿公开 URL（二选一）

- **Luxor sandbox 自带公开地址**：在 Luxor 控制台把 8000 端口暴露为公开 URL，记下地址。
- **没有自带地址时用 Cloudflare Tunnel**（临时地址，重启会变，正式提交前尽量换域名）：

```bash
cloudflared tunnel --url http://localhost:8000
```

把公开地址填进 `.env`：

```bash
# 在 shipdeploy 目录：
echo "PUBLIC_BASE_URL=https://<你的公开地址>" >> .env
```

验证：浏览器打开 `PUBLIC_BASE_URL/health` 能看到 ok。

## 6. 常驻运行（systemd）

```bash
sudo tee /etc/systemd/system/shipdeploy-worker.service > /dev/null <<'EOF'
[Unit]
Description=ShipDeploy worker
After=network.target docker.service

[Service]
WorkingDirectory=/root/shipdeploy/worker
ExecStart=/root/shipdeploy/.venv/bin/uvicorn worker:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=3
EnvironmentFile=/root/shipdeploy/.env

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now shipdeploy-worker
curl http://127.0.0.1:8000/health
```

WorkingDirectory 按实际解压路径改（`pwd` 看一下）。

## 7. 把 worker 地址填回 agent（最后一步）

Agentverse → ShipDeploy agent → 环境变量：

- `DEPLOY_WORKER_URL` = 第 5 步的公开地址
- `WORKER_API_KEY` = 第 3 步生成的密钥

保存后重启 agent，然后在 ASI:One 里发 `deploy demo` 做端到端测试：
应先收到「部署中」进度回复，随后收到能打开的 live URL。

## 8. 自检清单

- [ ] `PUBLIC_BASE_URL/health` 外网可达
- [ ] worker 常驻（重启机器后自动起来：`sudo reboot` 后再 curl 一次验证）
- [ ] ASI:One 里 `deploy demo` 拿到 live URL 并能打开
- [ ] `status` 显示 live + Health PASS
- [ ] 故意发一个不存在的仓库，收到诚实的失败原因
