# ShipDeploy 提交包 · 12 月 16 日晚（预填版）

截止：**2026-12-20（周日）15:59 北京时间**，距今约 3 天 22 小时。目标仍是 12 月 19 日晚交掉。

今晚已核实：[asi1.ai/ai/shipdeploy](https://asi1.ai/ai/shipdeploy) 页面可打开，
@shipdeploy 在线，页面显示 Chats 2。索引这关已经过了，评委搜得到你。
剩下唯一的技术卡点还是 worker 公开 URL 没填入——`deploy demo` 在今天 11:02
实测仍回复 worker 无响应。

## 今晚只做这一串（约 25 分钟，顺序别换）

1. **跑本地 worker（约 3 分钟）**：解压最新 `shipdeploy.zip`，运行
   `python run_local.py`（Windows 用 `py run_local.py`）。脚本会自测一次
   真实部署，并打印 `DEPLOY_WORKER_URL` 和 `WORKER_API_KEY` 两个值。
   窗口保持开着，别让电脑休眠。
2. **把两个值发给 Muse**：Muse 帮你填进 Agentverse hosted agent 并重启，
   你不用自己进后台找位置。重启后 Muse 立刻实测 `deploy demo`，
   拿到 live URL 就把截图证据留好。
3. **推 GitHub 公开仓库（约 5 分钟，可与第 1 步并行）**：
   在 GitHub 新建公开仓库 `shipdeploy` 后运行
   `git init && git add -A && git commit -m "ShipDeploy: ASI:One deployment agent"`，
   再 `git remote add origin https://github.com/<你的用户名>/shipdeploy.git && git push -u origin main`。
   推完把仓库链接发给 Muse。`.gitignore` 已挡住 `.env` 和本地密钥文件。
4. **发出两条邀约（约 2 分钟，文案在下面，复制即用）**：今晚发，明天起回收
   真实用户证据。证据标准：聊天截图 + 打开的 live URL 页面截图，2–3 份即可。

做完这四步，明天（12-17）只剩录 60–90 秒演示视频（脚本已备好，见
`DEMO_SCRIPT.md`，英文台词照念即可），12-18 走一遍提交表存草稿，12-19 正式提交。

## 提交表预填答案（12-18 直接粘贴，逐项点开链接验证后再提交）

- **ASI:One agent 链接**：https://asi1.ai/ai/shipdeploy
- **Job statement**：`I pay this agent to deploy my web app and give me a live URL.`
- **一句话介绍**：`Hire this agent in chat to deploy your web app from GitHub and get a live URL back.`
- **Which AI model runs your app?**：Other — ASI:One's own model（部署核心是确定性流程，不依赖 LLM；ASI:One 模型只回答自由提问）
- **Where does your project live / 代码在哪写**：I write code locally（本地编写，经 Agentverse Hosted Agent 上线）
- **GitHub 仓库**：今晚推完后填公开仓库链接
- **演示视频**：12-17 录完后填链接（60–90 秒，全程 ASI:One 聊天画面）
- **真实用户证据**：2–3 份聊天 + live URL 截图，回收后填

## 邀约文案（已更新为可搜到的正式链接）

发给开发者朋友（中文，复制即用）：

> 我在参加 Merry Shipmas 黑客松，做了一个部署 agent 叫 ShipDeploy：你在聊天里发一句 `deploy demo`，它就把一个网站部署上线并把链接发回来。能帮我试 2 分钟吗？试完把聊天截图和打开的页面截图发我就行，我要放进提交材料。链接：https://asi1.ai/ai/shipdeploy

发到 Merry Shipmas 社区（英文，复制即用）：

> ShipDeploy is live for the Fetch.ai challenge — hire it in chat to deploy your web app from GitHub and get a live URL back: https://asi1.ai/ai/shipdeploy — would love 2–3 fellow builders to try `deploy demo` and share a screenshot. Happy to test yours in return!

注意：第 2 步打通之前先别发邀约——现在发过去，对方发 `deploy demo` 只会
看到 worker 无响应。顺序是先打通、再发邀约。

## 云托管决定可以继续推迟

本地隧道足够支撑今晚打通、明天录视频、攒证据。Luxor 绑卡（拿 Power-Up
proof）和 Google 修卡两个决定都不用今晚做，12-19 提交前再定；评审周要稳，
届时把云机器的公开 URL 换进 `DEPLOY_WORKER_URL` 重启 agent 即可，worker
代码不用改。

## 提交前最后检查（12-19 逐项打勾）

- [ ] worker 常驻运行（关掉你的电脑它也在，或云机器已接管）
- [ ] 无痕窗口打开 agent 链接能进聊天；`hi` 有回复；`deploy demo` 拿到能打开的 URL
- [ ] 视频链接能打开，时长 60–90 秒
- [ ] 提交表每个链接都点开验证过；仓库无 .env / API key / seed
- [ ] Merry Shipmas 项目页：Main = Fetch.ai，Power-Up = Luxor
