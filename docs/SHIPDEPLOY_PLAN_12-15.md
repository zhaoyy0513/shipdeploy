# ShipDeploy 剩余步骤计划（12 月 15 日版）

今天：2026-12-15（周二，北京时间）。提交截止：**2026-12-20 15:59（北京时间）**。
目标：**12 月 19 日晚正式提交**，12 月 20 日只处理意外。
还剩约 5 天 7 小时。代码已完成并通过 28/28 测试，剩下的是上线、验证、攒证据和提交。

## 当前状态（已完成，不用再做）

- [x] Merry Shipmas 报名、Letter to Santa、ASI:One 激活完成
- [x] Main 挑战选了 Fetch.ai「Get your agent hired」（页面状态，建项目后锁定）
- [x] ShipDeploy 代码完成：ASI:One 聊天 agent + FastAPI 部署 worker + Nebius 失败解释（可选）
- [x] 28/28 测试通过；静态站 / Node 静态构建 / Node server 三种部署在沙箱内跑通并拿到 live URL
- [x] 演示脚本、提交清单、Agentverse 上线指南、给主办方的邮件草稿已备好

## 还没验证的两条路（今天必须验）

1. 真实 GitHub 克隆：沙箱网络拦了，要在 leon 的机器或 Luxor 上验
2. Agentverse mailbox 连接：同上，第一次真跑时验

## 按天计划

### 12-15（今天）：锁定 + 上线验证 —— 关键路径，不能滑

- [ ] **建项目锁定 Main**（leon 确认，Muse 执行，5 分钟）
  在 Merry Shipmas 按草稿建项目：ShipDeploy + Fetch.ai Main + Luxor/Nebius Power-Ups。
  完成标准：项目页显示 Main = Fetch.ai，Power-Ups = Luxor + Nebius。
- [ ] **推 GitHub 公开仓库**（leon 操作，Muse 陪跑，15 分钟）
  新建公开仓库 `shipdeploy`，解压 shipdeploy.zip 推上去；推之前扫一遍没有 .env / API key / seed。
  完成标准：仓库公开可打开，README 正常显示。Nebius Power-Up 需要这个。
- [ ] **本地跑通 deploy demo**（leon 操作，Muse 陪跑，20 分钟）
  按 AGENTVERSE_SETUP.md 第 1–3 步起 worker 和 agent，发一句 `deploy demo`。
  完成标准：拿到能打开的 live URL。这一步同时验证真实 GitHub 克隆路径。
- [ ] **Luxor 机器 + worker 公开 URL**（Muse 指导，30 分钟）
  开通 Luxor workspace（Shipmas $250 已结束，新账号 $100 免费 credits），worker 部署到 Luxor 并拿到公开 URL；若注册流程卡住，改本机 worker + Cloudflare Tunnel。
  完成标准：从外网能访问 worker 健康检查接口。
- [ ] **agent 连 mailbox + Agentverse 资料**（Muse 指导，30 分钟）
  agent 用 mailbox 或 Hosted 版上线，Agentverse 资料填好（名字、描述、job statement）。
  完成标准：在 ASI:One 里能搜到/打开 agent，第一句 `hi` 有回复。
- [ ] **陌生人测试**（Muse 模拟陌生人走一遍，15 分钟）
  按指南第 6 步：无痕打开 agent 链接，第一句直接发部署请求，不看说明书。
  完成标准：陌生人路径全程走通，卡点当场修。

今天的底线：前三项（建项目、推 GitHub、本地 demo）必须完成；后三项能做多少做多少，滑到明天上午也可以，但不能滑过 12-16。

### 12-16：真实仓库 + 攒证据

- [ ] 用 2–3 个真实 GitHub 仓库测试部署（静态、Node 各一），修发现的问题
- [ ] 接 Nebius 失败解释（可选，时间紧可以砍，不影响 Main 提交）
- [ ] 发出真实用户邀约：开发者朋友 2–3 人 + Merry Shipmas 社区自荐（文案在 TODAY_12-14.md）
- [ ] 回收第一批证据：聊天截图 + 打开的 live URL 截图
- [ ] 给其他参赛者反馈 2 条（提交的反馈门槛之一，顺手做）

完成标准：真实仓库部署成功至少 2 个；至少 1 份用户证据到手。

### 12-17：视频 + 文案

- [ ] 录 60–90 秒演示视频（脚本在 DEMO_SCRIPT.md），上传并确认链接可打开
- [ ] 写提交文案：job statement 已定 —— `I pay this agent to deploy my web app and give me a live URL.`
- [ ] 继续回收用户证据，凑齐 2–3 份
- [ ] 收到反馈 2 条，记录「one fix」并修掉

完成标准：视频链接可用；证据 2–3 份齐；反馈门槛过。

### 12-18：走一遍提交表

- [ ] 完整填写提交表并存草稿，每个链接点开验证
- [ ] 无痕窗口打开 agent 链接确认能聊，`deploy demo` 能拿到 URL
- [ ] 发 launch announcement（提交跟踪项之一）
- [ ] agent 和 worker 保持常驻在线

完成标准：提交表草稿完整，只差点提交。

### 12-19：正式提交

- [ ] 上午：最后复查 agent 链接、live URL、视频、仓库
- [ ] 下午/晚上：正式提交（不要等到 20 日）
- [ ] 提交后再次点开所有链接验证

### 12-20 15:59 前：只处理意外

- [ ] agent 保持在线到评审结束（链接死了是零分）
- [ ] 16:30 已有回访提醒，确认提交状态

## Credits 跟进（12-15 已复核，以下面为准）

- [ ] OpenAI $100：官方指南再次确认仅限 SF 现场签到。邮件草稿已备好（EMAIL_TO_ORGANIZER.md），leon 确认后发送问线上替代方式
- [x] Luxor $250：**活动已结束**（12-15 活动页显示 offer ended，活动 credits 不再发放）。新账号标准 $100 免费 credits，免费建 workspace；worker 仍可上 Luxor，卡住就本机 + Cloudflare Tunnel 兜底
- [x] Nebius $75：官方指南写明没有预付 voucher，$75 链接 404 与此一致，不用再等。Nebius Power-Up = 自付少量 token + 公开仓库 + 聊天实时 badge 证据（代码 12-15 已按此改好）

## 12-15 上午新增的关键事实（官方指南复核）

- **Agentverse 索引要 8–24 小时**：今天必须完成 agent 注册 + mailbox 连接，seed 定下后整周不换。今天的第 5 项从「能滑到明天」升级为不能滑。
- **评委 30 秒检查**：打开 `https://asi1.ai/ai/<handle>` → 发一句示例 prompt → 20 秒内要看到具体结果。代码已加即时 ack、部署中进度回复、12 秒 LLM 超时兜底。
- **陌生人第一句话审计已完成**：41 种第一句话逐个测过，修了带标点问候、SSH 链接、子路径链接、中文部署意图、GitLab 链接五类死角，测试 34/34 通过。

## 风险与取舍（时间不够时按这个顺序砍）

1. 先砍 Nebius 失败解释集成（可选功能，不影响部署主线）
2. 再砍 Node server 等边缘仓库类型，保证静态站 + Node 静态构建稳
3. 绝不能砍：agent 在线、第一句话能用、真实用户证据、演示视频 —— 这四项直接决定分数
