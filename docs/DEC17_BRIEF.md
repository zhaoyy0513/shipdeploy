# ShipDeploy · 12 月 17 日简报（规则复核版）

今天早上我复核了官方规则页和主页 FAQ，有两个重要更正，直接改变今天的安排。
截止不变：**12 月 20 日 15:59（北京时间）**，目标仍是 12 月 19 日晚提交。

## 更正 1：不需要演示视频

官方主页 FAQ 原文大意：不需要 demo video，也不需要 pitch deck；评委直接打开
你的 live link 试真东西，能用的公开链接 + 真实使用证明胜过精美演示。

我们之前按「Fetch.ai 要求 60–90 秒视频」排的 12-17 录视频计划作废。
今天省下的时间全部转到真正决定分数的两件事：**live link 能用** 和 **真实使用证明**。
（DEMO_SCRIPT.md 留着备用，万一提交表里有可选视频位再说。）

## 更正 2：提交的真正门槛是 Feedback 2/2/1，不是攒截图

官方规则：提交在项目通过三项同伴反馈检查后开启——

- **Give 2**：用 app 内的 tester link 测试 2 个其他参赛者的在线项目，
  每项目至少停留 45 秒并写具体意见；少于 45 秒不计，同队项目不计。
- **Receive 2**：先发布一个可运行的首个版本，至少 2 名其他参赛者测试并留言。
- **Ship 1**：发布至少一个与所收反馈挂钩的更新版本，并说明改了什么。

真实外部用户数是之后评分看的，不挡提交；但评分项「Do real people use it」
只算**外部真实用户**，同伴测试者/参赛者/投票者不算。所以两条线都要：
同伴反馈过门槛，外部用户（朋友、同事）拿评分。

## Luxor Power-Up 的 proof 要求（需要你拍板）

规则原文大意：Luxor proof 是公开仓库或 live link，能证明产品里真的跑了
Luxor Sandbox。**本地隧道 worker 不满足这个 proof。** 要拿 Luxor Power-Up，
必须真的在 Luxor 上跑一次 sandbox，而这需要先绑卡解锁 $100 credits。
不想绑卡的话，另一个选择是放弃 Luxor Power-Up，只拼 Fetch.ai Main
（$1,500）——这个决定最迟 12-19 提交前定，不用今天。

## 今天的顺序（12-17）

1. **跑修复版 run_local.py**（约 5 分钟，你操作，我陪跑）
   今早我实测发现旧脚本有个 bug：cloudflared 失败时会把
   `api.trycloudflare.com` 误认成隧道地址，然后自测报 403 崩溃，报错还看不懂。
   已修复：跳过 API 地址、隧道真失败时给清楚的报错。修复版在新 shipdeploy.zip 里。
   我今早在沙箱里重跑了 worker：自测部署 mdn 示例站 PASS（沙箱网络开不了
   Cloudflare 隧道，所以公网这步只能在你的机器上验）。
   跑通后把打印的两个值发我，我填进 Agentverse 并重启，立刻实测
   `deploy demo` 拿到 live URL。
2. **在 app 里发布首个可运行版本**（解锁 Receive 2 的前提）
   需要你登录 Merry Shipmas app（邮箱验证码，你把码发我或自己点）。
   发布后同伴才能通过 tester link 测 ShipDeploy 并留言。
3. **Give 2**：在 app 的 tester 列表里挑 2 个项目，我陪你逐个测满 45 秒、
   写具体反馈。
4. **发外部邀约**：worker 打通后，用提交包里的中文文案发给 2–3 个
   非参赛的朋友，回收聊天 + live URL 截图（评分用）。
5. **收到反馈后 Ship 1**：我当天把反馈对应的改动做掉并写好改动说明。

## 今天已核实的事实

- [asi1.ai/ai/shipdeploy](https://asi1.ai/ai/shipdeploy) 页面可达，显示 3 Chats
  （昨天是 2），starter 含 `deploy demo`；聊天需登录，本次只读检查没发消息。
- 截止 12-20 07:59 UTC = 北京时间 15:59，Rules 页原文确认，无新公告横幅。
- People's Choice 在 ASI:One 投 3 票，12-20 08:00 UTC 至 12-23 23:59 UTC。
- 社区聊天在 Alook（388 人），#shipped 频道是发项目找测试的地方。
- 提交表在登录后才可见，字段还没法逐项确认——登录后我第一时间核对。

## 还差你三件事（按顺序来，一件一件）

1. 跑修复版 run_local.py，把两个值发我（或告诉我脚本在哪一步卡住）。
2. 登录 Merry Shipmas app 的验证码（发布首版 + 看 tester 列表 + 核对提交表）。
3. Luxor 决定（绑卡拿 Power-Up proof / 放弃 Power-Up 只拼 Main），12-19 前定。
