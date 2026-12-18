# ShipDeploy · 12 月 14 日（周一）作战表

截止：12 月 20 日 15:59（北京时间），还剩约 6 天 7 小时。目标 12 月 19 日晚交掉。
今早复测：28/28 测试通过，worker 启动与健康检查正常，克隆失败时报错路径正常
（沙箱网络仍拦 GitHub 克隆，真实克隆要在你的机器/Luxor 上验证）。

## 今天只做 3 件事（约 45 分钟）

### 1. 锁定项目（1 分钟）— 先做这个
在 Merry Shipmas 里按草稿创建项目：ShipDeploy + Fetch.ai Main + Luxor/Nebius Power-Ups。
创建前 Main 只是页面状态，创建后才算锁定。建好后我接着帮你走 GitHub 和上线步骤。

### 2. 推 GitHub 公开仓库（15 分钟）
Nebius Power-Up 要求公开仓库，评委也会看代码。
- 新建公开仓库 `shipdeploy`，把 shipdeploy.zip 解压后推上去
- 推之前确认没有 .env / API key / seed（.gitignore 已备好，再扫一眼）
- README 已写好（job statement、架构、支持的仓库类型都在里面）

### 3. 本地跑通 deploy demo（20 分钟）
按 docs/AGENTVERSE_SETUP.md 第 1–3 步：起 worker、起 agent、发一句 `deploy demo`，
拿到能打开的 live URL 就算今天达标。这一步同时验证真实 GitHub 克隆路径。

## 今天顺手启动：真实用户证据（最容易拖到最后翻车的一项）
提交要求至少 2–3 个真人用过的证据。找人需要时间，今天就发出去，明天起陆续回收。

发给开发者朋友（复制即用）：

> 我在参加一个黑客马拉松，做了一个部署 agent：你在聊天里发一句 `deploy demo`，
> 它就把一个网站部署上线并把链接发回来。能帮我试 2 分钟吗？试完把聊天截图和
> 打开的页面截图发我就行，我要放进提交材料。链接：[agent 上线后填这里]

发到 Merry Shipmas 社区（英文版）：

> Building ShipDeploy for the Fetch.ai challenge — an agent you hire in chat
> to deploy your web app and get a live URL back. Once it's live I'll drop the
> link here; would love 2–3 fellow builders to try `deploy demo` and share a
> screenshot. Happy to test yours in return!

回收标准：聊天截图 + 打开的 live URL 页面截图，存成 2–3 张图即可。

## 往后几天（已排好，不用现在想）
- 12-15：Luxor 机器 + worker 公开 URL；agent mailbox；陌生人测试全过
- 12-16：真实仓库测试；接 Nebius 失败解释；回收用户证据
- 12-17：录 60–90 秒演示视频（脚本在 docs/DEMO_SCRIPT.md）；写提交文案
- 12-18：走一遍提交表存草稿
- 12-19：正式提交，提交后复查所有链接
- Credits：OpenAI $100 邮件已备好（docs/EMAIL_TO_ORGANIZER.md），确认后可发；
  Luxor $250 需你本人加支付方式；Nebius $75 链接曾 404，过两天再试
