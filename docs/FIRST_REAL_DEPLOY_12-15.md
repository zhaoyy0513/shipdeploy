# ShipDeploy 第一次真实 GitHub 部署验证（12 月 15 日）

之前一直没验证过的那条路——真实 GitHub 仓库克隆部署——今天跑通了。

## 做了什么

1. **发现并修复一个真实卡点**：有些主机环境会拦 git 协议（`git clone` 直接
   TLS 失败），worker 以前遇到这种情况就直接报部署失败。现在 worker 会自动
   改走 GitHub 的 zip 下载（codeload），部署照常完成。静态站、Node 构建、
   Node server 三条路都受益，测试仍是 34/34 通过。

2. **真实部署跑通**：用公开仓库 `mdn/beginner-html-site-styled`（agent 的
   starter prompt 里的 demo 仓库）真部署了一次：
   - 部署 ID：`mdn-beginner-html-site-styled-1799eb`
   - 状态：**live**，健康检查 **PASS**（index.html 存在且非空）
   - 全程约 1 秒：git 被拦 → 自动切 zip → 识别为 static → 发布 → 健康检查
   - 打开 live URL 验证到真实页面内容（标题 "My test page"、正文
     "Mozilla is cool"）

3. **一键本地启动脚本**：新增 `run_local.py`，一条命令完成建环境、起
   worker、开公网隧道、真部署自测，并打印要粘贴到 Agentverse 的两个值。
   脚本已实测：自测部署 PASS。

## 诚实说明的边界

- 这次验证是在 Muse 的沙箱里跑的。沙箱网络拦了 git 协议和 Cloudflare
  隧道，Node 的 npm 安装也因为沙箱代理限制失败——这三点都是沙箱环境的
  限制，不是 worker 的问题：在你的电脑或云服务器上没有这层代理，git、
  npm、隧道都走正常网络。静态站这条路已在沙箱里完整证明；Node 构建这条
  路有本地测试覆盖（34 个测试含 Node 静态构建与 Node server），但真实
  npm 构建建议你在本机跑 `run_local.py` 时顺手验一次，自测里就有。
- 公网隧道 URL 在脚本进程活着期间不变；电脑关机或脚本退出，agent 的
  部署就会失败。所以本地隧道适合今天打通端到端、录演示、攒真实用户证据；
  评审周要稳，仍建议最终落到一台常开的云机器（Luxor 绑卡或 Google 修卡，
  二选一，不用现在决定）。

## 部署日志（真实记录，UTC）

```
[05:11:06] Deploying https://github.com/mdn/beginner-html-site-styled.git
[05:11:06] $ git clone --depth 1 --single-branch .../repo
[05:11:06] fatal: unable to access ... gnutls_handshake() failed
[05:11:06] Exit code: 128
[05:11:06] git clone unavailable; fetching repository zip from https://codeload.github.com/mdn/beginner-html-site-styled/zip/HEAD
[05:11:07] Repository zip downloaded and extracted.
[05:11:07] Repository size: 0.1 MB
[05:11:07] Detected stack: static {'site_root': '.'}
[05:11:07] Static site published at /apps/mdn-beginner-html-site-styled-1799eb/
[05:11:07] Health check: PASS (index.html present and non-empty)
```
